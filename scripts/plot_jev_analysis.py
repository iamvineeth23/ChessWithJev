#!/usr/bin/env python3
"""Generate analysis plots for recorded Jev games (selected via --player).

Requires --player to name Jev's opponent (human, random or stockfish); only
games where Jev sat across that player are read from gamelog/rec (Jev move
rows carry confidence, Stockfish's top moves and the played-move evaluation).
Three themed PNG charts per opponent go to the output directory:

  1. jev-confidence-vs-move-number.png  - one confidence line per game.
  2. stockfish-eval-vs-move-number.png  - Stockfish's pawn evaluation after each
     of Jev's moves (Jev's perspective), one line per game; forced-mate
     evaluations carry no pawn value and are drawn open at the axis edge.
  3. jev-confidence-vs-cpl.png          - centipawn loss against confidence for
     every Jev decision, with a binned-median trend line; forced-mate decisions
     are excluded from the correlation (their synthetic centipawns) and drawn
     separately at the cap.

Theme (colors, monospace type, hard panel shadow) mirrors src/ui/board_assets.py.

Usage:
    .venv/bin/python scripts/plot_jev_analysis.py --player stockfish
    .venv/bin/python scripts/plot_jev_analysis.py --player human --records-dir gamelog/rec --out-dir gamelog --dpi 144

Filenames stay unsuffixed while the records directory holds a single
opponent; once several opponents mix in, each chart gains the '-<player>'
suffix (e.g. jev-confidence-vs-move-number-human.png) so sets don't collide.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RECORDS_DIR = REPO_ROOT / 'gamelog' / 'rec'
DEFAULT_OUT_DIR = REPO_ROOT / 'gamelog'

MATE_CP_ANCHOR = 10_000  # mate-in-n scores count as +/- (ANCHOR - STEP*|n|) centipawns
MATE_CP_STEP = 100
CP_LOSS_CAP = 1_500  # view cap for plot 3; bigger forced-mate swings are drawn at the cap

# Opponent seat types selectable via --player; 'jev' is always the analyzed side
# (same seat vocabulary as src/ui/board.py, minus the jev-vs-jev pairing).
OPPONENTS = ('human', 'random', 'stockfish')

# Theme copied from src/ui/board_assets.py (terminal green/gold panel look).
THEME = {
    'bg': '#0c1510',        # body background
    'chart': '#101b14',     # chart/panel background
    'shadow': '#080f0b',    # hard offset panel shadow
    'grid': '#425c48',      # --line
    'text': '#d7e8d6',
    'muted': '#779780',     # --muted
    'green': '#a8f0b0',     # --green (axis titles)
    'balance': '#e7cb7d',   # dashed balance/recommended accent
}

# One color per game, re-used across all three charts; stays inside the app palette.
GAME_COLORS = ['#a8f0b0', '#ffe28a', '#7fd7c4', '#d7e8d6', '#779780']


@dataclass
class Decision:
    """One of Jev's moves with everything the plots need."""

    move_number: int
    confidence: float | None      # 0..1, as logged
    balance: float | None         # -100..+100 win balance from Jev's perspective, after the move
    centipawn_loss: float | None  # best cp - played cp, floored at 0
    mate_driven: bool = False     # loss spans the ±10000 mate anchor (cp vs. mate mixes)
    pawn_eval: float | None = None    # played-move eval in pawns, Jev's view; None for mates
    mate_for_jev: bool | None = None  # None = not a mate score; True = mate favors Jev


@dataclass
class GameSeries:
    """Decisions of a single recorded game plus presentation metadata."""

    game_id: str
    jev_is_white: bool
    result_score: str
    termination: str
    depth: int | None
    color: str
    decisions: list[Decision]

    def move_numbers(self) -> list[int]:
        return [decision.move_number for decision in self.decisions]

    def confidences(self) -> list[float]:
        return [100 * decision.confidence for decision in self.decisions if decision.confidence is not None]

    def pawn_evals(self) -> tuple[list[int], list[float]]:
        """Move numbers and pawn evaluations (Jev's view); decisions beyond the pawn scale excluded."""
        pairs = [(decision.move_number, decision.pawn_eval) for decision in self.decisions
                 if decision.pawn_eval is not None]
        return ([move for move, _ in pairs], [value for _, value in pairs])

    def mate_points(self) -> list[tuple[int, bool]]:
        """Decisions scored as forced mate: (move_number, True when the mate favors Jev)."""
        return [(decision.move_number, decision.mate_for_jev) for decision in self.decisions
                if decision.mate_for_jev is not None]

    def losses(self) -> list[tuple[float, float]]:
        return [(100 * decision.confidence, decision.centipawn_loss)
                for decision in self.decisions
                if decision.confidence is not None and decision.centipawn_loss is not None]


# --------------------------------------------------------------------------- #
# Game record extraction (pure helpers, covered by tests)
# --------------------------------------------------------------------------- #

def load_game_records(records_dir: Path) -> list[dict]:
    """Load gamelog/rec JSON records ordered by file name; raise when none exist."""
    paths = sorted(records_dir.glob('*.json'))
    if not paths:
        raise ValueError(f'no game records (*.json) found in {records_dir}')
    records = []
    for path in paths:
        try:
            records.append(json.loads(path.read_text()))
        except json.JSONDecodeError as error:
            raise ValueError(f'{path} is not valid JSON: {error}') from error
    return records


def jev_color(record: dict) -> str:
    """Which color Jev played in this record ('white' or 'black')."""
    for color in ('white', 'black'):
        player = record.get('players', {}).get(color) or {}
        if player.get('type') == 'jev':
            return color
    raise ValueError(f'no jev player in {record.get("game_id", "<record>")}')


def jev_moves(record: dict) -> list[dict]:
    """Only Jev's moves - Stockfish moves carry no confidence or top-move rows."""
    color = jev_color(record)
    return [move for move in record.get('moves', []) if move.get('color') == color]


def jev_opponent_type(record: dict) -> str:
    """Which player type Jev's opponent is ('stockfish', 'human' or 'random')."""
    players = record.get('players') or {}
    jev_seats = {color for color, seat in players.items() if seat and seat.get('type') == 'jev'}
    if len(jev_seats) != 1:
        raise ValueError(f'expected exactly one jev player in {record.get("game_id", "<record>")}')
    opponent = players.get(({'white', 'black'} - jev_seats).pop())
    return (opponent or {}).get('type')


def select_player_records(records: list[dict], player: str) -> list[dict]:
    """Only records where Jev played against the given opponent type."""
    return [record for record in records if jev_opponent_type(record) == player]


def plot_filename_suffix(records: list[dict], player: str) -> str:
    """Filename suffix that keeps opposing record sets apart.

    A directory holding a single opponent keeps today's unsuffixed chart
    names; from the first mixed-set directory on, '-<player>' is appended.
    """
    opponent_types = {jev_opponent_type(record) for record in records}
    return '' if len(opponent_types) == 1 else f'-{player}'


def score_to_cp(score: dict | None) -> float | None:
    """Engine score dict to centipawns; mate scores as +/- (10000 - 100*|n|) cp.

    Mirrors analysis_state.encode_score shapes: {'cp': n}, {'mate': n} and
    {'mate_given': 0} (mate already delivered = at/beyond the anchor).
    """
    if score is None:
        return None
    if 'mate_given' in score:
        return float(MATE_CP_ANCHOR)
    mate = score.get('mate')
    if mate is not None:
        sign = -1 if mate < 0 else 1
        return sign * (MATE_CP_ANCHOR - MATE_CP_STEP * abs(mate))
    cp = score.get('cp')
    return float(cp) if cp is not None else None


def mate_distance(score: dict | None) -> int | None:
    """Signed mate distance (plies to mate, 0 for mate_given); None when not mate-shaped."""
    if not score:
        return None
    if 'mate_given' in score:
        return 0
    return score.get('mate')


def is_mate_score(score: dict | None) -> bool:
    """True for the mate shapes of encode_score ({'mate': n} / {'mate_given': 0})."""
    return mate_distance(score) is not None


def rank1_scores(move: dict) -> tuple[dict | None, dict | None]:
    """The rank-1 top-move's score dict and the played move's score dict."""
    top_moves = [top for top in (move.get('stockfish_top_moves') or []) if top]
    if not top_moves:
        return None, None
    best = min(top_moves, key=lambda top: top.get('rank') if top.get('rank') is not None else sys.maxsize)
    return best.get('score_white'), move.get('stockfish_played_score_white')


def centipawn_loss(move: dict) -> float | None:
    """Best evaluated move minus played move (White perspective), floored at 0.

    The played move can legitimately tie or edge past the stored rank-1 line at
    equal analysis depth, so losses never go negative.
    """
    best_score, played_score = rank1_scores(move)
    best_cp = score_to_cp(best_score)
    played_cp = score_to_cp(played_score)
    if best_cp is None or played_cp is None:
        return None
    return max(0.0, best_cp - played_cp)


def is_mate_driven(move: dict) -> bool:
    """True when the loss's magnitude comes from the ±(10000 - 100n) anchor, not real cp.

    Mixing a cp score with a mate score (or mates of opposite sign) bakes the
    10000 anchor into best - played, creating artificial checkmate-scale CPL.
    Same-sign mate distances cancel the anchor, so those losses stay.
    """
    best_score, played_score = rank1_scores(move)
    best_mate, played_mate = mate_distance(best_score), mate_distance(played_score)
    if best_mate is None and played_mate is None:
        return False
    if (best_mate is None) != (played_mate is None):  # cp vs. mate contrast
        return True
    return best_mate * played_mate < 0


def jev_balance(record: dict, move: dict) -> float | None:
    """Logged post-move balance (-100..+100, White perspective) flipped to Jev's side."""
    evaluation = move.get('evaluation') or {}
    wdl = evaluation.get('wdl_expectation_white')
    if not isinstance(wdl, (int, float)):
        return None
    balance = 200 * wdl - 100
    return -balance if jev_color(record) == 'black' else balance


def played_pawn_eval(record: dict, move: dict) -> float | None:
    """Stockfish's eval of the played move in pawns, from Jev's perspective.

    Forced-mate scores carry no meaningful pawn value and are marked separately
    on the chart, so they yield None here.
    """
    score = move.get('stockfish_played_score_white')
    if is_mate_score(score):
        return None
    cp = score_to_cp(score)
    if cp is None:
        return None
    pawns = cp / 100.0
    return -pawns if jev_color(record) == 'black' else pawns


def played_mate_side(record: dict, move: dict) -> bool | None:
    """For mate-shaped played scores: True when the mate favors Jev; None otherwise."""
    score = move.get('stockfish_played_score_white')
    if not is_mate_score(score):
        return None
    if score.get('mate_given') is not None:
        return True  # mate already delivered: by the mover, i.e. Jev
    white_mates = (score.get('mate') or 0) >= 0
    return white_mates if jev_color(record) == 'white' else not white_mates


def build_series(records: list[dict]) -> list[GameSeries]:
    """Turn records into per-game decision series with a stable plot color each."""
    series = []
    for index, record in enumerate(records):
        jev_is_white = jev_color(record) == 'white'
        result = record.get('result') or {}
        evaluator = record.get('evaluator') or {}
        decisions = []
        for position, move in enumerate(jev_moves(record), start=1):
            decisions.append(Decision(
                move_number=position,
                confidence=move.get('confidence'),
                balance=jev_balance(record, move),
                centipawn_loss=centipawn_loss(move),
                mate_driven=is_mate_driven(move),
                pawn_eval=played_pawn_eval(record, move),
                mate_for_jev=played_mate_side(record, move),
            ))
        series.append(GameSeries(
            game_id=str(record.get('game_id', f'game-{index + 1}')),
            jev_is_white=jev_is_white,
            result_score=str(result.get('score', '?')),
            termination=str(result.get('termination', '?')),
            depth=evaluator.get('depth'),
            color=GAME_COLORS[index % len(GAME_COLORS)],
            decisions=decisions,
        ))
    return series


def spearman(xs: list[float], ys: list[float]) -> float:
    """Spearman rank correlation (average ranks for ties), -1..1; NaN for constant data."""
    if len(xs) != len(ys) or not xs:
        return float('nan')

    def ranks(values: list[float]) -> list[float]:
        order = sorted(range(len(values)), key=lambda index: values[index])
        output = [0.0] * len(values)
        start = 0
        while start < len(order):
            end = start
            while end + 1 < len(order) and values[order[end + 1]] == values[order[start]]:
                end += 1
            average = (start + end) / 2
            for position in range(start, end + 1):
                output[order[position]] = average
            start = end + 1
        return output

    rank_x, rank_y = ranks(xs), ranks(ys)
    mean_x, mean_y = statistics.fmean(rank_x), statistics.fmean(rank_y)
    covariance = sum((x - mean_x) * (y - mean_y) for x, y in zip(rank_x, rank_y))
    variance_x = sum((x - mean_x) ** 2 for x in rank_x)
    variance_y = sum((y - mean_y) ** 2 for y in rank_y)
    if variance_x == 0 or variance_y == 0:
        return float('nan')
    return covariance / (variance_x * variance_y) ** 0.5


def binned_medians(points: list[tuple[float, float]], bins: int = 6) -> tuple[list[float], list[float]]:
    """Split by x into equal-count ordered chunks; return (bin centers, medians of y)."""
    ordered = sorted(points)
    if not ordered:
        return [], []
    size = max(1, len(ordered) // bins)
    centers, medians = [], []
    for start in range(0, len(ordered), size):
        chunk = ordered[start:start + size]
        centers.append(statistics.fmean(x for x, _ in chunk))
        medians.append(statistics.median(y for _, y in chunk))
    return centers, medians


def confidence_cpl_points(series: list[GameSeries]) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    """(confidence, CPL) pairs split into regular vs. mate-driven decisions.

    Mate scores become synthetic centipawns (anchor - step*n), so mate-driven
    decisions are reported separately instead of entering the loss correlation.
    """
    regular, mate_driven = [], []
    for game in series:
        for decision in game.decisions:
            if decision.confidence is None or decision.centipawn_loss is None:
                continue
            pair = (100 * decision.confidence, decision.centipawn_loss)
            (mate_driven if decision.mate_driven else regular).append(pair)
    return regular, mate_driven


def correlation(series: list[GameSeries]) -> float:
    """Spearman ρ(confidence, CPL); mate-driven decisions carry synthetic loss."""
    regular, _ = confidence_cpl_points(series)
    return spearman([confidence for confidence, _ in regular], [loss for _, loss in regular])


# --------------------------------------------------------------------------- #
# Plotting (matplotlib, styled after the app's evaluation charts)
# --------------------------------------------------------------------------- #

def pawn_tick_step(span: int) -> int:
    """Integer pawn gridline spacing keeping ~13 or fewer ticks on the eval axis."""
    for step in (1, 2, 3, 4, 5, 6, 10, 20, 50):
        if span / step <= 13:
            return step
    return 50


def pawn_zero_fraction(top: float, bottom: float) -> float:
    """Axes-fraction height where the 0-pawn line sits between the axis bounds.

    Plot 2 shades the panel above zero in green and below zero in dark, so the
    split must come from the data limits rather than the top of the scale.
    """
    return (0 - bottom) / (top - bottom)

def _import_matplotlib():
    """Headless matplotlib with the app's monospace font stack resolved."""
    import matplotlib
    matplotlib.use('Agg', force=True)
    from matplotlib import font_manager
    available = {font.name for font in font_manager.fontManager.ttflist}
    wanted = ['SFMono-Regular', 'Consolas', 'Menlo', 'DejaVu Sans Mono']
    matplotlib.rcParams.update({
        'font.family': [name for name in wanted if name in available] or ['DejaVu Sans Mono'],
        'axes.unicode_minus': False,  # not every mono font has U+2212
    })
    return matplotlib


def _style_axes(ax, *, x_ticks=None, y_ticks=None, y_labels=None) -> None:
    """Panel look: chart background, 1px grid border, muted grid.

    No offset shadow rectangle: unlike sized app cards, a plain patched slab is
    not covered by the axes fill and reads as a stray misaligned box.
    """
    ax.set_facecolor(THEME['chart'])
    for key, spine in ax.spines.items():
        spine.set(color=THEME['grid'], linewidth=1.1)
    ax.tick_params(colors=THEME['grid'], labelcolor=THEME['muted'], labelsize=9.5, length=0, pad=7)
    if x_ticks is not None:
        ax.set_xticks(list(x_ticks))
    if y_ticks is not None:
        ax.set_yticks(y_ticks)
        if y_labels is not None:
            ax.set_yticklabels(y_labels)
    ax.grid(True, color=THEME['grid'], linewidth=0.8, alpha=0.75)
    ax.set_axisbelow(True)


def _panel_header(figure, kicker: str, title: str, meta: str = '') -> None:
    # Bold title leads the header; kicker + meta share the small row beneath it,
    # both sitting clear of the legend strip anchored just above the panel.
    figure.text(0.094, 0.966, title.upper(), color=THEME['green'], fontsize=17,
                va='top', fontweight='bold')
    figure.text(0.094, 0.924, kicker.upper(), color=THEME['muted'], fontsize=10.5,
                va='top', fontweight='bold')
    if meta:
        figure.text(0.947, 0.924, meta.upper(), color=THEME['muted'], fontsize=9.5, va='top', ha='right')


def _panel_footer(figure, left: str, right: str) -> None:
    figure.text(0.094, 0.048, left.upper(), color=THEME['muted'], fontsize=8.5)
    figure.text(0.947, 0.048, right.upper(), color=THEME['muted'], fontsize=8.5, ha='right')


def _axis_title(figure, label: str) -> None:
    figure.text(0.094 + 0.855 / 2, 0.122, label.upper(), color=THEME['green'],
                fontsize=10.5, fontweight='bold', ha='center')


def _y_axis_title(figure, label: str) -> None:
    figure.text(0.030, 0.175 + 0.645 / 2, label.upper(), color=THEME['green'],
                fontsize=10.5, fontweight='bold', rotation=90, ha='center', va='center')


def _glow_line(ax, xs, ys, color: str, linewidth: float = 1.9) -> None:
    """Line with the app's soft glow (evaluation-chart drop-shadow look)."""
    ax.plot(xs, ys, color=color, linewidth=linewidth + 3.2, alpha=0.18,
            solid_capstyle='round', zorder=3)
    ax.plot(xs, ys, color=color, linewidth=linewidth, solid_capstyle='round', zorder=4)


def _final_marker(ax, x: float, y: float, color: str) -> None:
    """chart-last-point: filled dot with a chart-background ring."""
    ax.scatter([x], [y], s=110, facecolor=color, edgecolor=THEME['chart'], linewidth=1.4, zorder=6)


def game_handles_labels(series: list[GameSeries], marker: bool = False):
    import matplotlib.pyplot as plt
    labels, handles = [], []
    for index, game in enumerate(series, start=1):
        handle = plt.Line2D([], [], color=game.color, linewidth=2)
        if marker:
            handle.set_marker('o')
            handle.set_markersize(6.5)
            handle.set_markeredgecolor(THEME['chart'])
        handles.append(handle)
        labels.append(f'GAME {index} · {game.result_score} · {len(game.decisions)}')
    return handles, labels


def plot_confidence(series: list[GameSeries], out_path: Path, dpi: int, opponent: str) -> None:
    """Plot 1 - Jev's confidence (0-100%) after each of its moves, one line per game."""
    import matplotlib.pyplot as plt

    figure = plt.figure(figsize=(10, 6.3), facecolor=THEME['bg'])
    ax = figure.add_axes((0.094, 0.175, 0.855, 0.645))
    max_moves = max(len(game.decisions) for game in series)
    _style_axes(ax, x_ticks=range(5, max_moves + 1, 5),
                y_ticks=(0, 25, 50, 75, 100),
                y_labels=('0%', '25%', '50%', '75%', '100%'))
    ax.set_xlim(0.3, max_moves + 0.3)
    ax.set_ylim(-3, 103)

    for game in series:
        moves, confidences = game.move_numbers(), game.confidences()
        _glow_line(ax, moves, confidences, game.color)
        _final_marker(ax, moves[-1], confidences[-1], game.color)

    _legend(ax, *game_handles_labels(series))
    _panel_header(figure, f'Jev vs {opponent}',
                  'Jev confidence vs. move number',
                  f'{len(series)} records')
    _panel_footer(figure, '1 = jev’s first decision',
                  'ChessWithJev')
    _axis_title(figure, 'Jev move number')
    figure.savefig(out_path, dpi=dpi, facecolor=THEME['bg'])
    plt.close(figure)


def plot_evaluations(series: list[GameSeries], out_path: Path, dpi: int, opponent: str) -> None:
    """Plot 2 - Stockfish's pawn evaluation after each of Jev's moves (Jev's perspective)."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    figure = plt.figure(figsize=(10, 6.3), facecolor=THEME['bg'])
    ax = figure.add_axes((0.094, 0.175, 0.855, 0.645))

    # Axis spans at least +3..-10 pawns (default view) and stretches as real
    # evaluations demand, so a lost position stays distinguishable from -1.
    all_values = [value for game in series for value in game.pawn_evals()[1]]
    top = max(3, math.ceil(max(all_values))) if all_values else 3
    bottom = min(-10, math.floor(min(all_values)) - 1) if all_values else -10
    step = pawn_tick_step(top - bottom)
    pin_inset = (top - bottom) * 0.03  # keep edge pins fully inside the panel

    max_moves = max(len(game.decisions) for game in series)
    tick_values = list(range(bottom, top + step, step))
    _style_axes(ax, x_ticks=range(5, max_moves + 1, 5), y_ticks=tick_values,
                y_labels=[str(value) if value == 0 else f'{value:+d}' for value in tick_values])
    ax.set_xlim(0.3, max_moves + 0.3)
    ax.set_ylim(bottom, top)

    # Zone shades like the app's evaluation chart: faint green above even, dark below.
    zero_fraction = pawn_zero_fraction(top, bottom)
    ax.add_patch(Rectangle((0, zero_fraction), 1, 1 - zero_fraction, transform=ax.transAxes,
                           facecolor=THEME['green'], alpha=0.035, edgecolor='none', zorder=0.2))
    ax.add_patch(Rectangle((0, 0), 1, zero_fraction, transform=ax.transAxes,
                           facecolor=THEME['shadow'], alpha=0.30, edgecolor='none', zorder=0.2))
    ax.axhline(0, color=THEME['balance'], linewidth=1.3, linestyle=(0, (5, 4)), zorder=2)

    for game in series:
        moves, values = game.pawn_evals()
        if moves:
            _glow_line(ax, moves, values, game.color)
        for move_number, for_jev in game.mate_points():
            pin = top if for_jev else bottom
            offset = -pin_inset if for_jev else pin_inset
            ax.scatter([move_number], [pin + offset], s=60, facecolor='none', edgecolor=game.color,
                       linewidth=1.6, zorder=4)
        last = game.decisions[-1]
        final_y = last.pawn_eval
        if final_y is None:  # game ended in mate territory: end on its edge pin
            final_y = top if last.mate_for_jev else bottom
            final_y += -pin_inset if last.mate_for_jev else pin_inset
        _final_marker(ax, last.move_number, final_y, game.color)

    _legend(ax, *game_handles_labels(series))

    mates = [for_jev for game in series for _, for_jev in game.mate_points()]
    for_jev_count = sum(1 for for_jev in mates if for_jev)
    parts = []
    if for_jev_count:
        parts.append(f'{for_jev_count} forced mates for Jev '
                     f'drawn open at the +{top} pawn ceiling')
    if len(mates) - for_jev_count:
        parts.append(f'{len(mates) - for_jev_count} forced mates against Jev '
                     f'drawn open at the {bottom} pawn floor')
    if parts:
        ax.text(0.978, 0.955, ' · '.join(parts), color=THEME['muted'], fontsize=9,
                transform=ax.transAxes, va='top', ha='right')

    _panel_header(figure, f'Jev vs {opponent}',
                  'Stockfish evaluation vs. move number',
                  'evaluation from Jev’s perspective')
    _panel_footer(figure, 'after each of Jev’s moves · evaluation in pawns, from Jev’s perspective',
                  'ChessWithJev')
    _axis_title(figure, 'Jev move number')
    _y_axis_title(figure, 'stockfish eval (pawns)')
    figure.savefig(out_path, dpi=dpi, facecolor=THEME['bg'])
    plt.close(figure)


def plot_confidence_loss(series: list[GameSeries], out_path: Path, dpi: int, opponent: str) -> None:
    """Plot 3 - centipawn loss of every Jev decision against its confidence."""
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MultipleLocator

    points = [(*loss, game_id) for game_id, game in enumerate(series, start=1) for loss in game.losses()]
    confidences = [confidence for confidence, _, _ in points]
    losses = [loss for _, loss, _ in points]
    game_ids = [game_id for _, _, game_id in points]

    figure = plt.figure(figsize=(10, 6.3), facecolor=THEME['bg'])
    ax = figure.add_axes((0.094, 0.175, 0.855, 0.645))
    _style_axes(ax, x_ticks=range(0, 101, 25), y_ticks=list(range(0, CP_LOSS_CAP + 1, 250)))
    ax.set_yticklabels(['0', '250', '500', '750', '1000', '1250', '1500+'])
    ax.set_xlim(-3, 103)
    ax.set_ylim(-40, CP_LOSS_CAP * 1.06)
    ax.xaxis.set_major_locator(MultipleLocator(25))

    for (confidence, loss, game_id) in zip(confidences, losses, game_ids):
        color = GAME_COLORS[(game_id - 1) % len(GAME_COLORS)]
        if loss > CP_LOSS_CAP:  # forced-mate swings: drawn hollow, pinned at the cap
            ax.scatter([confidence], [CP_LOSS_CAP], s=60, facecolor='none', edgecolor=color,
                       linewidth=1.6, zorder=4)
        else:
            ax.scatter([confidence], [loss], s=44, facecolor=color, edgecolor=color,
                       linewidth=1.0, zorder=4, alpha=0.9)

    centers, medians = binned_medians([(confidence, min(loss, CP_LOSS_CAP))
                                       for confidence, loss in zip(confidences, losses)])
    ax.plot(centers, medians, color=THEME['balance'], linewidth=1.8, linestyle=(0, (5, 4)),
            solid_capstyle='round', zorder=5)

    regular, mate_driven = confidence_cpl_points(series)
    rho = correlation(series)
    handles, _ = game_handles_labels(series, marker=True)
    _legend(ax, handles, [f'GAME {index} · {game.result_score} · {len(game.decisions)}'
                          for index, game in enumerate(series, start=1)])
    ax.text(0.978, 0.955, f'spearman ρ (confidence → cpl) = {rho:+.2f} · n = {len(regular)}',
            color=THEME['muted'], fontsize=10, transform=ax.transAxes, va='top', ha='right')
    if mate_driven:
        note = f'{len(mate_driven)} forced-mate decisions excluded from ρ'
        if all(loss > CP_LOSS_CAP for _, loss in mate_driven):
            note += f' · drawn open at the {CP_LOSS_CAP} cp cap'
        ax.text(0.978, 0.9, note,
                color=THEME['muted'], fontsize=9, transform=ax.transAxes, va='top', ha='right')

    _panel_header(figure, f'Jev vs {opponent}',
                  'Jev confidence vs. centipawn loss',
                  meta='')
    _panel_footer(figure, 'dashed: median loss per confidence quantile',
                  'ChessWithJev')
    _axis_title(figure, 'Jev confidence')
    _y_axis_title(figure, 'centipawn loss (cp)')
    figure.savefig(out_path, dpi=dpi, facecolor=THEME['bg'])
    plt.close(figure)


def _legend(ax, handles, labels) -> None:
    """Legend strip above the panel so data lines are never covered."""
    legend = ax.legend(handles, labels, loc='lower center', bbox_to_anchor=(0.5, 1.012),
                       ncols=max(len(labels), 1), frameon=True,
                       facecolor=THEME['bg'], edgecolor=THEME['grid'],
                       fontsize=9, handlelength=1.7, columnspacing=1.9,
                       handletextpad=0.55, labelcolor=THEME['text'], framealpha=1,
                       borderpad=0.6)
    legend.get_frame().set_linewidth(1.0)


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #

# Chart-name stems (without extension); filenames gain '-<player>' once the
# records directory holds games against more than one opponent.
PLOTS = {'jev-confidence-vs-move-number': plot_confidence,
         'stockfish-eval-vs-move-number': plot_evaluations,
         'jev-confidence-vs-cpl': plot_confidence_loss}


def print_summary(series: list[GameSeries], opponent: str = '') -> None:
    """Console companion: what the charts say, per game and overall."""
    print()
    if opponent:
        print(f'  Jev vs {opponent}')
    for index, game in enumerate(series, start=1):
        final = game.decisions[-1].balance
        losses = [decision.centipawn_loss for decision in game.decisions if decision.centipawn_loss is not None]
        median_loss = statistics.median(losses) if losses else float('nan')
        print(f'  Game {index} · {game.game_id} · {game.result_score} ({game.termination}) · '
              f'{len(game.decisions)} Jev moves · final balance {final:+.0f} · median CPL {median_loss:.0f} cp')
    regular, mate_driven = confidence_cpl_points(series)
    rho = correlation(series)
    excluded = f' (+{len(mate_driven)} forced-mate excluded from ρ)' if mate_driven else ''
    print(f'  Overall · n = {len(regular)} Jev decisions{excluded} · '
          f'spearman ρ (confidence → cpl) = {rho:+.2f}')


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--records-dir', type=Path, default=DEFAULT_RECORDS_DIR,
                        help=f'directory with game record JSON files (default: {DEFAULT_RECORDS_DIR})')
    parser.add_argument('--player', type=str.casefold, required=True, choices=OPPONENTS,
                        help='opponent whose games against Jev to plot: '
                             f'{", ".join(OPPONENTS)}')
    parser.add_argument('--out-dir', type=Path, default=DEFAULT_OUT_DIR,
                        help=f'directory to write the PNG plots into (default: {DEFAULT_OUT_DIR})')
    parser.add_argument('--dpi', type=int, default=144, help='PNG resolution (default: 144)')
    options = parser.parse_args(argv)

    records = load_game_records(options.records_dir)
    selected = select_player_records(records, options.player)
    if not selected:
        parser.error(f'no Jev games vs. {options.player!r} in {options.records_dir}')

    series = build_series(selected)
    suffix = plot_filename_suffix(records, options.player)
    options.out_dir.mkdir(parents=True, exist_ok=True)
    for stem, plot in PLOTS.items():
        plot_path = options.out_dir / f'{stem}{suffix}.png'
        plot(series, plot_path, options.dpi, opponent=options.player)
        print(f'  wrote {plot_path}')
    print_summary(series, opponent=options.player)
    return 0


if __name__ == '__main__':
    sys.exit(main())
