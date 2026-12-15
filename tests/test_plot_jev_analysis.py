import json
import importlib.util
import math
import sys
from pathlib import Path

import pytest

SCRIPT_PATH = Path(__file__).resolve().parents[1] / 'scripts' / 'plot_jev_analysis.py'


@pytest.fixture()
def plots() -> object:
    """Load scripts/plot_jev_analysis.py as a module without running its main()."""
    spec = importlib.util.spec_from_file_location('plot_jev_analysis', SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules['plot_jev_analysis'] = module  # dataclasses need the owning module registered
    spec.loader.exec_module(module)
    return module


def record(game_id: str = 'g1', jev: str = 'white', opponent: str = 'stockfish') -> dict:
    """Minimal game record with Jev on one side and the chosen opponent on the other."""
    return {
        'game_id': game_id,
        'players': {
            'white': {'type': 'jev' if jev == 'white' else opponent},
            'black': {'type': opponent if jev == 'white' else 'jev'},
        },
        'result': {'score': '1-0' if jev == 'white' else '0-1', 'termination': 'checkmate'},
        'evaluator': {'engine': 'stockfish', 'depth': 12},
        'moves': [],
    }


def write_records(directory: Path, records: list[dict]) -> list[Path]:
    directory.mkdir()
    paths = []
    for index, record_json in enumerate(records, start=1):
        path = directory / f'{record_json["game_id"]}.json'
        path.write_text(json.dumps(record_json))
        paths.append(path)
    return paths


def jev_move(move_number: int, *, confidence: float | None = 0.5, wdl: float = 0.5,
            best: dict | None = None, played: dict | None = None) -> dict:
    move = {
        'ply': move_number * 2,
        'move_number': move_number,
        'color': 'white',
        'evaluation': {'wdl_expectation_white': wdl},
    }
    if confidence is not None:
        move['confidence'] = confidence
    if best is not None:
        move['stockfish_top_moves'] = [{'rank': 1, 'san': 'x', 'score_white': best}]
    if played is not None:
        move['stockfish_played_score_white'] = played
    return move


def stockfish_move(move_number: int) -> dict:
    return {'ply': move_number * 2 + 1, 'move_number': move_number, 'color': 'black',
            'evaluation': {'wdl_expectation_white': 0.5},
            'stockfish_played_score_white': {'cp': 0}}


# --------------------------------------------------------------------------- #
# extraction helpers
# --------------------------------------------------------------------------- #

def test_jev_moves_returns_only_jev_side_moves(plots):
    game = record(jev='white')
    game['moves'] = [jev_move(1), stockfish_move(1), jev_move(2, confidence=0.1)]
    moves = plots.jev_moves(game)
    assert [move['color'] for move in moves] == ['white', 'white']
    assert [move['move_number'] for move in moves] == [1, 2]


def test_jev_moves_finds_black_jev_and_fails_without_jev(plots):
    game = record(jev='black')
    game['moves'] = [jev_move(1), stockfish_move(1)]
    game['moves'][0]['color'] = 'black'
    game['moves'][1]['color'] = 'white'
    assert [move['color'] for move in plots.jev_moves(game)] == ['black']
    with pytest.raises(ValueError):
        plots.jev_moves({'game_id': 'none',
                         'players': {'white': {'type': 'stockfish'}, 'black': {'type': 'stockfish'}}})


def test_jev_opponent_type_reports_the_non_jev_seat(plots):
    assert plots.jev_opponent_type(record()) == 'stockfish'
    assert plots.jev_opponent_type(record('g2', opponent='human')) == 'human'
    assert plots.jev_opponent_type(record('g3', jev='black', opponent='random')) == 'random'
    both_jev = record('g4', opponent='stockfish')
    both_jev['players']['black'] = {'type': 'jev'}
    with pytest.raises(ValueError, match='exactly one jev player'):
        plots.jev_opponent_type(both_jev)  # Jev vs Jev is not a chartable pairing
    with pytest.raises(ValueError, match='exactly one jev player'):
        plots.jev_opponent_type({'game_id': 'g5',
                                 'players': {'white': {'type': 'stockfish'}, 'black': {'type': 'human'}}})


def test_select_player_records_keeps_only_matching_opponent_games(plots):
    opponents = [record('g1', opponent='human'), record('g2'),
                 record('g3', opponent='random'), record('g4', opponent='human')]
    human = plots.select_player_records(opponents, 'human')
    assert [entry['game_id'] for entry in human] == ['g1', 'g4']
    assert [entry['game_id'] for entry in plots.select_player_records(opponents, 'stockfish')] == ['g2']
    assert plots.select_player_records([], 'stockfish') == []


def test_plot_filename_suffix_only_separates_mixed_record_sets(plots):
    assert plots.plot_filename_suffix([record()], 'stockfish') == ''
    assert plots.plot_filename_suffix([record('g1'), record('g2', jev='black')], 'stockfish') == ''
    assert plots.plot_filename_suffix([record('g1'), record('g2', opponent='human')], 'stockfish') == '-stockfish'
    assert plots.plot_filename_suffix([record('g1'), record('g2', opponent='human')], 'human') == '-human'


def test_score_to_cp_converts_cp_and_mate_scores(plots):
    assert plots.score_to_cp({'cp': 38}) == 38.0
    assert plots.score_to_cp({'cp': -38}) == -38.0
    assert plots.score_to_cp({'mate': 3}) == 9700.0
    assert plots.score_to_cp({'mate': -2}) == -9800.0
    assert plots.score_to_cp({'mate': 0}) == 10000.0
    assert plots.score_to_cp({'mate_given': 0}) == 10000.0  # encode_score's third shape
    assert plots.score_to_cp({'cp': None}) is None
    assert plots.score_to_cp(None) is None


def test_centipawn_loss_uses_best_ranked_move_and_floors_at_zero(plots):
    assert plots.centipawn_loss(jev_move(1, best={'cp': 100}, played={'cp': 80})) == 20.0
    assert plots.centipawn_loss(jev_move(1, best={'mate': 4}, played={'cp': 0})) == 9600.0
    assert plots.centipawn_loss(jev_move(1, best={'cp': 100}, played={'cp': 120})) == 0.0


def test_centipawn_loss_needs_top_moves_and_scores(plots):
    no_tops = jev_move(1, best={'cp': 10}, played={'cp': 0})
    no_tops['stockfish_top_moves'] = []
    assert plots.centipawn_loss(no_tops) is None
    assert plots.centipawn_loss(jev_move(1, played={'cp': 0}, best={'cp': 10})) == 10.0
    without_played = jev_move(1, best={'cp': 10})
    assert plots.centipawn_loss(without_played) is None


def test_centipawn_loss_prefers_lowest_rank(plots):
    scrambled = jev_move(1, best={'cp': 100}, played={'cp': 80})
    scrambled['stockfish_top_moves'] = [
        {'rank': 2, 'san': 'y', 'score_white': {'cp': 50}},
        {'rank': 1, 'san': 'x', 'score_white': {'cp': 100}},
    ]
    assert plots.centipawn_loss(scrambled) == 20.0


def test_is_mate_driven_flags_anchor_spanning_losses(plots):
    assert plots.is_mate_driven(jev_move(1, best={'mate': 4}, played={'cp': 0}))
    assert plots.is_mate_driven(jev_move(1, best={'cp': 0}, played={'mate': -2}))
    delivered = jev_move(1, best={'cp': 10}, played={'mate_given': 0})
    assert plots.is_mate_driven(delivered)
    crossed = jev_move(1, best={'mate': 3}, played={'mate': -3})  # won position -> lost
    assert plots.is_mate_driven(crossed)
    # both sides mate at the same sign: the 10000 anchor cancels out of best - played
    assert not plots.is_mate_driven(jev_move(1, best={'mate': -9}, played={'mate': -5}))
    assert not plots.is_mate_driven(jev_move(1, best={'cp': 100}, played={'cp': 80}))
    assert not plots.is_mate_driven(jev_move(1))  # no analysis at all


def test_confidence_cpl_points_split_around_mate_decisions(plots):
    game = record()
    game['moves'] = [
        jev_move(1, confidence=0.8, best={'cp': 100}, played={'cp': 60}),  # regular: loss 40
        jev_move(2, confidence=0.1, best={'mate': 4}, played={'cp': 0}),   # anchor-driven: loss 9600
        jev_move(3, confidence=0.6, best={'mate': -9}, played={'mate': -5}),  # mate distance only: loss 400
        jev_move(4, confidence=0.5),                                       # not analysed
    ]
    single = plots.build_series([game])[0]
    regular, mate_driven = plots.confidence_cpl_points([single])
    assert regular == [(80.0, 40.0), (60.0, 400.0)]
    assert mate_driven == [(10.0, 9600.0)]
    assert plots.confidence_cpl_points([]) == ([], [])


def test_jev_balance_flips_perspective_for_black(plots):
    assert plots.jev_balance(record(), jev_move(1, wdl=0.8)) == 60.0
    assert plots.jev_balance(record(), jev_move(1, wdl=0.2)) == -60.0

    black = record(jev='black')
    assert plots.jev_balance(black, jev_move(1, wdl=0.8)) == -60.0
    assert plots.jev_balance(black, {'move_number': 1}) is None


def test_played_pawn_eval_flips_perspective_and_skips_mates(plots):
    assert plots.played_pawn_eval(record(), jev_move(1, played={'cp': -150})) == -1.5
    assert plots.played_pawn_eval(record(jev='black'), jev_move(1, played={'cp': -150})) == 1.5
    assert plots.played_pawn_eval(record(), jev_move(1, played={'mate': -2})) is None
    assert plots.played_pawn_eval(record(), jev_move(1)) is None


def test_played_mate_side_reports_favoring_direction(plots):
    white, black = record(), record(jev='black')
    assert plots.played_mate_side(white, jev_move(1, played={'mate': -1})) is False
    assert plots.played_mate_side(white, jev_move(1, played={'mate': 3})) is True
    assert plots.played_mate_side(black, jev_move(1, played={'mate': 3})) is False
    assert plots.played_mate_side(white, jev_move(1, played={'mate_given': 0})) is True
    assert plots.played_mate_side(white, jev_move(1, played={'cp': 40})) is None


def test_pawn_evals_and_mate_points_split_decisions(plots):
    game = record()
    game['moves'] = [
        jev_move(1, played={'cp': -50}),   # -0.5 pawns for Jev
        jev_move(2, played={'mate': -1}),  # no pawn value: mate against Jev
    ]
    single = plots.build_series([game])[0]
    assert single.pawn_evals() == ([1], [-0.5])
    assert single.mate_points() == [(2, False)]


def test_pawn_tick_steps_keep_the_axis_gridded(plots):
    assert plots.pawn_tick_step(5) == 1
    assert plots.pawn_tick_step(14) == 2
    assert plots.pawn_tick_step(27) == 3
    assert plots.pawn_tick_step(200) == 20


def test_pawn_zero_fraction_splits_the_scale_at_zero(plots):
    assert plots.pawn_zero_fraction(3, -10) == pytest.approx(10 / 13)
    assert plots.pawn_zero_fraction(3, -24) == pytest.approx(24 / 27)
    assert plots.pawn_zero_fraction(2, -2) == pytest.approx(0.5)


def capture_render(monkeypatch) -> dict:
    """Run a plot call while keeping a handle to the rendered figure open."""
    import matplotlib.figure

    captured = {}
    original = matplotlib.figure.Figure.savefig

    def capture(self, *args, **kwargs):
        captured['fig'] = self
        return original(self, *args, **kwargs)

    monkeypatch.setattr(matplotlib.figure.Figure, 'savefig', capture)
    return captured


def pawn_series(plots) -> list:
    """One game whose played evals straddle zero, for zone-shade assertions."""
    game = record('g1')
    game['moves'] = [
        jev_move(1, played={'cp': 50}),    # +0.5 pawns, Jev ahead
        jev_move(2, played={'cp': -100}),  # -1.0 pawns, Stockfish ahead
    ]
    return plots.build_series([game])


def test_build_series_numbers_moves_per_game_and_keeps_metadata(plots):
    game_one = record('a')
    game_one['moves'] = [
        jev_move(1, wdl=0.6, best={'cp': 100}, played={'cp': 0}),
        stockfish_move(1),
        jev_move(2, wdl=0.4, best={'cp': 200}, played={'cp': 100}),
    ]
    game_two = record('b', jev='black')
    black_move = jev_move(1, wdl=0.3)      # white 30% -> Jev favored 70%: +40 black
    later_black_move = jev_move(2, wdl=0.8)  # white 80% -> Jev losing 60%: -60 black
    for move in (black_move, later_black_move):
        move['color'] = 'black'
    game_two['moves'] = [stockfish_move(1), black_move, stockfish_move(2), later_black_move]
    game_two['moves'][0]['color'] = 'white'  # both stockfish moves belong to the white side
    game_two['moves'][2]['color'] = 'white'

    series = plots.build_series([game_one, game_two])
    white_game, black_game = series
    assert white_game.game_id == 'a' and white_game.jev_is_white
    assert [decision.balance for decision in white_game.decisions] == [20.0, -20.0]
    assert [decision.centipawn_loss for decision in white_game.decisions] == [100.0, 100.0]
    assert [decision.pawn_eval for decision in white_game.decisions] == [0.0, 1.0]

    assert not black_game.jev_is_white
    assert [decision.balance for decision in black_game.decisions] == [40.0, -60.0]
    assert [decision.centipawn_loss for decision in black_game.decisions] == [None, None]
    assert all(decision.pawn_eval is None for decision in black_game.decisions)
    assert all(decision.mate_for_jev is None for decision in black_game.decisions)
    assert black_game.decisions[0].confidence == 0.5
    assert black_game.result_score == '0-1'

    assert white_game.color != black_game.color
    assert white_game.result_score == '1-0' and black_game.result_score == '0-1'
    assert white_game.depth == 12

    # move numbers count Jev's own decisions, not the raw move_number field
    assert [decision.move_number for decision in white_game.decisions] == [1, 2]
    assert [decision.move_number for decision in black_game.decisions] == [1, 2]


def test_build_series_keeps_moves_without_confidence(plots):
    game = record()
    game['moves'] = [jev_move(1, confidence=None, wdl=0.5), jev_move(2, confidence=0.3, wdl=0.5)]
    decisions = plots.build_series([game])[0].decisions
    assert [decision.confidence for decision in decisions] == [None, 0.3]


def test_load_game_records_errors_are_friendly(plots, tmp_path):
    with pytest.raises(ValueError, match='no game records'):
        plots.load_game_records(tmp_path)
    (tmp_path / 'broken.json').write_text('{oops')
    with pytest.raises(ValueError, match='not valid JSON'):
        plots.load_game_records(tmp_path)


# --------------------------------------------------------------------------- #
# panel styling
# --------------------------------------------------------------------------- #

def test_eval_zones_shade_above_and_below_zero(plots, monkeypatch, tmp_path):
    captured = capture_render(monkeypatch)
    plots.plot_evaluations(pawn_series(plots), tmp_path / 'eval.png', 72, opponent='stockfish')

    ax = captured['fig'].axes[0]
    green, dark = [patch for patch in ax.patches if patch.get_zorder() == 0.2]
    zero = plots.pawn_zero_fraction(3, -10)  # view stays at the +3..-10 default
    assert ax.get_ylim() == pytest.approx((-10, 3))
    assert zero == pytest.approx(green.get_y())          # green starts at 0 pawns
    assert 1 - zero == pytest.approx(green.get_height())
    assert zero == pytest.approx(dark.get_height())      # dark fills space below
    assert 0 == pytest.approx(dark.get_y())


def test_panels_have_no_offset_shadow_rectangle(plots, monkeypatch, tmp_path):
    captured = capture_render(monkeypatch)
    plots.plot_evaluations(pawn_series(plots), tmp_path / 'eval.png', 72, opponent='human')

    strays = [patch for patch in captured['fig'].axes[0].patches
              if not patch.get_clip_on() or patch.get_zorder() <= -1]
    assert strays == []


def test_panel_header_puts_a_bold_title_on_top(plots):
    plots._import_matplotlib()
    import matplotlib.pyplot as plt

    fig = plt.figure()
    plots._panel_header(fig, 'game analysis row', 'Jev confidence vs. cpl', meta='5 records')
    try:
        texts = {text.get_text(): text for text in fig.texts}
        title = texts['JEV CONFIDENCE VS. CPL']
        kicker = texts['GAME ANALYSIS ROW']
        meta = texts['5 RECORDS']
        assert title.get_fontweight() == 'bold'
        assert title.get_color() == plots.THEME['green']
        assert title.get_position()[1] > kicker.get_position()[1]   # title is the top line
        assert meta.get_position()[1] == pytest.approx(kicker.get_position()[1])
    finally:
        plt.close(fig)


def test_panel_kicker_shows_only_the_pairing(plots, tmp_path, monkeypatch):
    game = record('g1')
    game['moves'] = [jev_move(1, confidence=0.8, wdl=0.5, best={'cp': 10}, played={'cp': 9})]
    captured = capture_render(monkeypatch)
    plots.plot_confidence(plots.build_series([game]), tmp_path / 'conf.png', 72, opponent='stockfish')

    texts = [text.get_text().lower() for text in captured['fig'].texts]
    assert 'jev vs stockfish' in texts
    removed = ('game analysis', 'decision monitoring', 'position trajectory', 'decision quality')
    assert not any(phrase in text for text in texts for phrase in removed)


def test_cpl_panel_shows_no_formula_meta(plots, tmp_path, monkeypatch):
    game = record('g1')
    game['moves'] = [jev_move(1, confidence=0.8, wdl=0.5, best={'cp': 30}, played={'cp': 12})]
    captured = capture_render(monkeypatch)
    plots.plot_confidence_loss(plots.build_series([game]), tmp_path / 'cpl.png', 72, opponent='stockfish')

    texts = [text.get_text().lower() for text in captured['fig'].texts]
    assert not any('centipawn loss =' in text or 'mate = ±' in text for text in texts)
    assert 'jev confidence vs. centipawn loss' in texts  # only the title remains on top


def test_eval_panel_meta_says_the_perspective(plots, tmp_path, monkeypatch):
    captured = capture_render(monkeypatch)
    plots.plot_evaluations(pawn_series(plots), tmp_path / 'eval.png', 72, opponent='stockfish')

    texts = [text.get_text().replace('’', "'").lower() for text in captured['fig'].texts]
    assert "evaluation from jev's perspective" in texts
    assert not any('positive =' in text or 'negative =' in text for text in texts)  # old wording gone


def test_eval_panel_marks_each_game_once_at_its_line_end(plots, tmp_path, monkeypatch):
    game = record('g1')
    game['moves'] = [
        jev_move(1, played={'cp': 50}),
        jev_move(2, played={'mate': -1}),
        jev_move(3, played={'mate': -1}),  # repeated detections draw no extra markers
        jev_move(4, played={'mate': -1}),
    ]
    captured = capture_render(monkeypatch)
    plots.plot_evaluations(plots.build_series([game]), tmp_path / 'eval.png', 72, opponent='stockfish')

    ax = captured['fig'].axes[0]
    assert [text.get_text() for text in ax.texts] == [
        'M', 'M = Stockfish detects forced mate against Jev']
    x, y = ax.texts[0].xy  # annotation anchored at the end dot
    assert x == 2  # at the first detection, not the repeats
    assert y == pytest.approx(0.5)  # at the line's last evaluated height, not an edge pin
    dots = ax.collections[0].get_offsets()  # the end dot now sits at the line's tip
    assert len(dots) == 1
    assert list(dots[0]) == pytest.approx([2, 0.5])


def test_eval_panel_extends_the_line_horizontally_to_a_first_detection(plots, tmp_path, monkeypatch):
    game = record('g1')
    game['moves'] = [
        jev_move(1, played={'cp': 50}),
        jev_move(2, played={'cp': -100}),  # last numerical evaluation: -1.0 pawns
        jev_move(3, played={'mate': -1}),
        jev_move(4, played={'mate': -1}),
    ]
    captured = capture_render(monkeypatch)
    plots.plot_evaluations(plots.build_series([game]), tmp_path / 'eval.png', 72, opponent='stockfish')

    ax = captured['fig'].axes[0]
    main_line = ax.lines[-1]  # the crisp stroke, not its glow underlay
    last_x, last_y = main_line.get_xydata()[-1]
    assert last_x == pytest.approx(3)  # line reaches the detection move
    assert last_y == pytest.approx(-1.0)  # carried horizontally, no invented score
    assert ax.texts[0].xy == pytest.approx((3, -1.0))  # M anchored at the bridge's end dot


def test_eval_panel_keeps_valid_evals_after_a_mid_line_detection(plots, tmp_path, monkeypatch):
    game = record('g1')  # the Game 1 shape: mate detected, evals return, mate again
    game['moves'] = [
        jev_move(1, played={'cp': 50}),
        jev_move(2, played={'mate': -1}),
        jev_move(3, played={'cp': -40}),
        jev_move(4, played={'cp': -30}),
        jev_move(5, played={'mate': -1}),
    ]
    captured = capture_render(monkeypatch)
    plots.plot_evaluations(plots.build_series([game]), tmp_path / 'eval.png', 72, opponent='stockfish')

    ax = captured['fig'].axes[0]
    assert [text.get_text() for text in ax.texts if text.get_text() == 'M'] == ['M']
    x, y = ax.texts[0].xy
    assert (x, y) == pytest.approx((4, -0.3))  # anchored at the line's end where evals ran out
    xs = {float(point[0]) for point in ax.lines[-1].get_xydata()}
    assert xs == {1, 3, 4}  # evals after the detection stay drawn; no horizontal bridge


def test_eval_panel_explains_the_m_marker_from_the_mate_side(plots, tmp_path, monkeypatch):
    def explanation():
        return [text.get_text().lower() for text in captured['fig'].axes[0].texts
                if 'forced mate' in text.get_text().lower()]

    winning = record('win')
    winning['moves'] = [jev_move(1, played={'cp': 50}), jev_move(2, played={'mate': 3})]
    captured = capture_render(monkeypatch)
    plots.plot_evaluations(plots.build_series([winning]), tmp_path / 'eval.png', 72, opponent='random')
    assert explanation() == ['m = stockfish detects forced mate for jev']

    losing = record('lose')
    losing['moves'] = [jev_move(1, played={'cp': 50}), jev_move(2, played={'mate': -1})]
    captured = capture_render(monkeypatch)
    plots.plot_evaluations(plots.build_series([losing]), tmp_path / 'eval.png', 72, opponent='stockfish')
    assert explanation() == ['m = stockfish detects forced mate against jev']


def test_no_footer_cites_the_source_directory(plots, tmp_path, monkeypatch):
    game = record('g1')
    game['moves'] = [jev_move(1, confidence=0.8, wdl=0.5, best={'cp': 30}, played={'cp': 12})]
    series = plots.build_series([game])
    captured = capture_render(monkeypatch)

    plots.plot_confidence(series, tmp_path / 'conf.png', 72, opponent='stockfish')
    texts = [text.get_text().replace('’', "'").lower() for text in captured['fig'].texts]
    assert not any('gamelog' in text for text in texts)
    assert not any('first decision' in text for text in texts)  # numbering note removed

    plots.plot_evaluations(pawn_series(plots), tmp_path / 'eval.png', 72, opponent='stockfish')
    texts = [text.get_text().replace('’', "'").lower() for text in captured['fig'].texts]
    assert not any('gamelog' in text for text in texts)

    plots.plot_confidence_loss(series, tmp_path / 'cpl.png', 72, opponent='stockfish')
    texts = [text.get_text().replace('’', "'").lower() for text in captured['fig'].texts]
    assert not any('gamelog' in text for text in texts)
    assert 'dashed: median loss per confidence quantile' in texts  # remaining note survives


def test_confidence_panel_meta_omits_the_engine_depth(plots, tmp_path, monkeypatch):
    game = record('g1')
    game['moves'] = [jev_move(1, confidence=0.8, wdl=0.5, best={'cp': 30}, played={'cp': 12})]
    captured = capture_render(monkeypatch)
    plots.plot_confidence(plots.build_series([game]), tmp_path / 'conf.png', 72, opponent='stockfish')

    texts = [text.get_text().lower() for text in captured['fig'].texts]
    assert not any('depth' in text for text in texts)
    assert not any('records' in text for text in texts)  # record count meta removed


def test_confidence_panel_names_the_y_axis(plots, tmp_path, monkeypatch):
    game = record('g1')
    game['moves'] = [jev_move(1, confidence=0.8, wdl=0.5, best={'cp': 30}, played={'cp': 12})]
    captured = capture_render(monkeypatch)
    plots.plot_confidence(plots.build_series([game]), tmp_path / 'conf.png', 72, opponent='stockfish')

    texts = [text.get_text().lower() for text in captured['fig'].texts]
    assert 'jev confidence (%)' in texts


# --------------------------------------------------------------------------- #
# statistics helpers
# --------------------------------------------------------------------------- #

def test_spearman_detects_monotonic_and_tied_rankings(plots):
    assert plots.spearman([1, 2, 3], [10, 20, 30]) == pytest.approx(1.0)
    assert plots.spearman([1, 2, 3], [30, 20, 10]) == pytest.approx(-1.0)
    # average ranks on the tied pair (1.5, 1.5, 3) dilute the correlation
    assert plots.spearman([1, 1, 2], [5, 7, 9]) == pytest.approx(1.5 / 3 ** 0.5)
    assert math.isnan(plots.spearman([7, 7, 7], [1, 2, 3]))  # zero x variance
    assert math.isnan(plots.spearman([1, 2, 3], [4, 4, 4]))  # zero y variance
    assert math.isnan(plots.spearman([], []))
    assert math.isnan(plots.spearman([1, 2], [1]))  # mismatched lengths


def test_binned_medians_evenly_chunks_sorted_points(plots):
    points = [(x * 10, y * 10) for x, y in zip(range(6), range(6))]
    centers, medians = plots.binned_medians(points, bins=3)
    assert centers == pytest.approx([5.0, 25.0, 45.0])
    assert medians == pytest.approx([5.0, 25.0, 45.0])
    assert plots.binned_medians([], bins=3) == ([], [])


def test_correlation_speaks_of_confidence_and_excludes_mate_decisions(plots):
    game = record()
    game['moves'] = [
        jev_move(1, confidence=0.10, best={'cp': 10}, played={'cp': 9}),   # loss 1
        jev_move(2, confidence=0.20, best={'cp': 10}, played={'cp': 8}),   # loss 2
        jev_move(3, confidence=0.30, best={'cp': 10}, played={'cp': 7}),   # loss 3
        jev_move(4, confidence=0.05, best={'mate': 4}, played={'cp': 0}),  # loss 9600 (synthetic)
    ]
    single = plots.build_series([game])[0]  # regular points: higher confidence, higher loss
    assert plots.correlation([single]) == pytest.approx(1.0)
    # without the exclusion the synthetic 9600 cp loss would dominate the ranking
    assert plots.spearman([10, 20, 30, 5], [1, 2, 3, 9600]) < 0


# --------------------------------------------------------------------------- #
# end to end
# --------------------------------------------------------------------------- #

def test_main_writes_three_png_charts(plots, tmp_path):
    game_one = record('g1')
    game_one['moves'] = [
        jev_move(1, confidence=0.8, wdl=0.55, best={'cp': 30}, played={'cp': 28}),
        jev_move(2, confidence=0.4, wdl=0.2, best={'cp': 200}, played={'cp': 40}),
        jev_move(3, confidence=0.9, wdl=0.05, best={'cp': 10}, played={'cp': 10}),
    ]
    game_two = record('g2', jev='black')
    black_move = jev_move(1, confidence=0.6, wdl=0.4, best={'mate': -2}, played={'mate': -3})
    black_move['color'] = 'black'
    del black_move['stockfish_top_moves']
    black_move['stockfish_top_moves'] = [{'rank': 1, 'san': 'x', 'score_white': {'mate': 3}}]
    game_two['moves'] = [stockfish_move(1), black_move]
    game_two['moves'][0]['color'] = 'white'

    write_records(tmp_path / 'rec', [game_one, game_two])
    out_dir = tmp_path / 'plots'

    exit_code = plots.main(['--records-dir', str(tmp_path / 'rec'), '--out-dir', str(out_dir),
                            '--dpi', '72', '--player', 'stockfish'])

    assert exit_code == 0
    names = {path.name for path in out_dir.iterdir()}
    assert names == {f'{stem}.png' for stem in plots.PLOTS}  # single-opponent set: plain names
    for path in out_dir.iterdir():
        assert path.stat().st_size > 0


def test_main_requires_the_player_option(plots, tmp_path):
    write_records(tmp_path / 'rec', [record()])

    with pytest.raises(SystemExit) as exit_info:
        plots.main(['--records-dir', str(tmp_path / 'rec'), '--out-dir', str(tmp_path / 'plots')])

    assert exit_info.value.code == 2
    assert not (tmp_path / 'plots').exists()  # nothing is produced without --player


def test_main_rejects_unknown_player_choices(plots, tmp_path):
    write_records(tmp_path / 'rec', [record()])

    with pytest.raises(SystemExit) as exit_info:
        plots.main(['--records-dir', str(tmp_path / 'rec'), '--player', 'magnus'])

    assert exit_info.value.code == 2


def test_main_errors_when_the_records_hold_no_games_for_the_player(plots, tmp_path, capsys):
    write_records(tmp_path / 'rec', [record()])

    with pytest.raises(SystemExit) as exit_info:
        plots.main(['--records-dir', str(tmp_path / 'rec'), '--out-dir', str(tmp_path / 'plots'),
                    '--dpi', '72', '--player', 'human'])

    assert exit_info.value.code == 2
    assert 'no Jev games vs.' in capsys.readouterr().err
    assert not (tmp_path / 'plots').exists()


def test_main_accepts_cased_player_values(plots, tmp_path, monkeypatch):
    game = record()
    game['moves'] = [jev_move(1, confidence=0.9, wdl=0.5, best={'cp': 10}, played={'cp': 9})]
    write_records(tmp_path / 'rec', [game])
    captured = capture_render(monkeypatch)

    exit_code = plots.main(['--records-dir', str(tmp_path / 'rec'), '--out-dir', str(tmp_path / 'plots'),
                            '--dpi', '72', '--player', 'Stockfish'])

    assert exit_code == 0
    assert 'fig' in captured  # the player was matched after casefolding


def test_main_writes_suffixed_charts_when_opponents_mix(plots, tmp_path):
    stockfish_game = record('s1')
    stockfish_game['moves'] = [
        jev_move(1, confidence=0.9, wdl=0.5, best={'cp': 10}, played={'cp': 9}),
    ]
    human_game = record('h1', opponent='human')
    human_game['moves'] = [
        jev_move(1, confidence=0.3, wdl=0.5, best={'cp': 40}, played={'cp': 20}),
    ]
    write_records(tmp_path / 'rec', [stockfish_game, human_game])
    out_dir = tmp_path / 'plots'

    exit_code = plots.main(['--records-dir', str(tmp_path / 'rec'), '--out-dir', str(out_dir),
                            '--dpi', '72', '--player', 'human'])

    assert exit_code == 0
    names = {path.name for path in out_dir.iterdir()}
    assert names == {f'{stem}-human.png' for stem in plots.PLOTS}  # mixed dir: per-player names
    for path in out_dir.iterdir():
        assert path.stat().st_size > 0
