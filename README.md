# ChessWithJev

![title](docs/images/banner.png)

A desktop chess application built with NiceGUI to review how good `Jev` from [typesafe.ai](https://typesafe.ai) is at decision making for Chess. Play against `Jev` as human, Stockfish, random moves, or even `Jev`; compare Stockfish analysis; and export completed games as PGN.

Feel free to clone or fork to add support. This is just a hobby project, so don't rely on fast response to any issues. Fast fixes == Fork and do it yourself!

## Requirements

- Python 3.12 or newer
- [Stockfish](https://stockfishchess.org/download/) on your `PATH` or at `/usr/games/stockfish` on Linux
- Homebrew on macOS if the setup script needs to install Stockfish
- On Linux: Debian/Ubuntu with `apt`, sudo access, and a graphical desktop session

**Note:** while Linux maybe supported, I have not yet tested it.

## Install

Clone the repository, then run:

```bash
bash scripts/setup.sh
```

The script creates a local `.venv` and installs the Python dependencies. On macOS, it installs Stockfish with Homebrew when necessary. On Linux, it uses apt to install Stockfish, venv support, and Qt system libraries, then installs the Qt webview backend in `.venv`. Use a Python 3.12+ installation as `python3`; run setup as your regular user (sudo is used for apt only).

## Configure Jev

Jev is optional (if this is not your goal, although why?). It is used only when you select `jev` as a player in the application.

1. Create an API key in your TypeSafe account.
2. Set it in the shell where you will launch the application:

   ```bash
   export JEV_API_KEY="your-api-key"
   ```

   OR

   Create a `.env` file with similar to `.env.example` and add your Jev API key in it. Then run the following:

   ```
   set -a
   source .env
   set +a
   ```

3. Start the app from that same shell.

    ```bash
    .venv/bin/chess
    ```

The Evaluation tab compares the position after each played move with the position after Stockfish's best alternative from the same pre-move position. Both lines use depth-18 post-move evaluations from White's perspective; matching moves share the same value.

## Game files

- `gamelog/latest.json` contains the most recently completed game. After Undo, it follows the revised game, including replacement moves.
- **Save** writes dated JSON and PGN copies under `gamelog/rec/`.
- Each JSON log records every move with the Stockfish evaluation after it (`evaluation.wdl_expectation_white`), the top 5 alternative moves Stockfish proposed for that ply as shown in the Move Analysis tab (`stockfish_top_moves`, `null` until that ply has been analysed), the Stockfish eval of the actually played move (`stockfish_played_score_white`, same scale/condition as the top moves, for deriving centipawn loss), and when Jev is a player, Jev's `confidence` in each of its own moves plus its top 5 move recommendations with their probabilities (`jev_top_moves`, absent on other players' moves).
- **Export PGN** writes the current game under `gamelog/pgn/`.

## Analysis plots

Generate three themed analysis charts (app-style colors) for the saved games in `gamelog/rec/` that Jev played against a chosen opponent:

```bash
.venv/bin/python scripts/plot_jev_analysis.py --player stockfish
```

`--player` is required and selects the opponent seating (`stockfish`, `human` or `random`, case-insensitive). Pass it once per opponent to get one separate chart set per pairing, e.g. `--player human` charts only the Jev vs. Human games.

- `gamelog/jev-confidence-vs-move-number.png` — Jev's confidence after each of its moves, one line per game.
- `gamelog/stockfish-eval-vs-move-number.png` — Stockfish's pawn evaluation after each of Jev's moves, from Jev's perspective, one line per game. The axis starts at +3/-10 pawns and stretches with the data; forced-mate positions carry no pawn value and are drawn as open markers at the axis edge.
- `gamelog/jev-confidence-vs-cpl.png` — every Jev decision as confidence vs. centipawn loss with a median trend line; the axis is capped at 1500 cp. Forced-mate decisions have no meaningful centipawn loss, so they are excluded from the reported correlation and drawn as open markers at the cap.

While `gamelog/rec/` holds games against a single opponent, the filenames above stay unsuffixed. From the first mixed-opponent directory on, each chart gains its player suffix — `gamelog/jev-confidence-vs-move-number-human.png`, `gamelog/jev-confidence-vs-cpl-stockfish.png`, and so on — so one opponent's set never overwrites another's.

Operationally: `--records-dir` and `--out-dir` override the `gamelog/rec` and `gamelog` defaults, `--dpi` sets resolution. The script also prints a per-game summary (final balance, median centipawn loss) and the Spearman correlation ρ(confidence, centipawn loss) over the non-forced-mate decisions, and exits with an error instead of running if no saved game matches `--player`.

## Development

Run the test suite with:

```bash
.venv/bin/python -m pytest -q
```

## Jev implemenation idea

The idea was simple to use the `choice` of `jev` to rate all available legal moves and choose the best one.

i.e 
```
Chess position (FEN) → Generate legal moves → Jev Choice → Rank moves → Play highest-rated move
```

This works because of a well-known chess composition by Nenad Petrović demonstrated a position with `218` legal moves that can actually be reached through a legal sequence of moves from the standard game start. 
As of 04.10.2026, latest `jev` can handle up to 256 choices.
