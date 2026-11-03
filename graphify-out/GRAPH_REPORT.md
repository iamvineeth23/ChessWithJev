# Graph Report - ChessWithJev  (2026-11-02)

## Corpus Check
- 24 files · ~89,347 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 410 nodes · 895 edges · 25 communities (17 shown, 8 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 34 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `086560a7`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- GameController
- board.py
- .sync
- test_board.py
- build_series
- GameSeries
- Position
- test_plot_jev_analysis.py
- BoardView Interaction Flow
- test_linux_support.py
- mock_stockfish
- ChessWithJev
- graphify.js
- opencode.json
- BoardView.play_move
- setup.sh
- Application Stack
- Repository-Only Scope
- User-Facing README Policy
- write_pgn
- correlation
- plot_jev_analysis.py
- centipawn_loss
- .pawn_evals
- test_analysis_state.py

## God Nodes (most connected - your core abstractions)
1. `BoardView` - 114 edges
2. `Position` - 39 edges
3. `GameController` - 30 edges
4. `write_game_log()` - 17 edges
5. `jev_move()` - 17 edges
6. `GameSeries` - 15 edges
7. `plot_evaluations()` - 15 edges
8. `plot_confidence_loss()` - 14 edges
9. `build_page()` - 14 edges
10. `record()` - 14 edges

## Surprising Connections (you probably didn't know these)
- `test_initial_analysis_does_not_block_building_the_game()` --uses--> `GameController`  [INFERRED]
  tests/test_board.py → src/game/controller.py
- `test_move_analysis_loss_and_played_move_outside_top_five()` --uses--> `GameController`  [INFERRED]
  tests/test_board.py → src/game/controller.py
- `test_undo_updates_current_log_and_replacement_moves_without_changing_saved_copies()` --indirect_call--> `write_game_log()`  [INFERRED]
  tests/test_board.py → src/game/log.py
- `test_square_coordinates()` --calls--> `square_name()`  [INFERRED]
  tests/test_board.py → src/ui/board_view.py
- `test_piece_images_are_distinct_svgs()` --calls--> `piece_image()`  [INFERRED]
  tests/test_board.py → src/ui/board_view.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Board Interaction Pipeline** — graphify_out_memory_query_20260926_072013_3a4a3fd3_yes_follow_these_paths_boardview_flow, graphify_out_memory_query_20260926_072013_3a4a3fd3_yes_follow_these_paths_position, graphify_out_memory_query_20260926_072013_3a4a3fd3_yes_follow_these_paths_sync, graphify_out_memory_query_20260926_072013_3a4a3fd3_yes_follow_these_paths_rendering [EXTRACTED 1.00]
- **BoardView UI Coordination** — graphify_out_memory_query_20260928_112254_c179070d_why_does_boardview_connect_board_view_tests_to_pos_boardview, graphify_out_memory_query_20260926_072013_3a4a3fd3_yes_follow_these_paths_position, graphify_out_memory_query_20260928_112254_c179070d_why_does_boardview_connect_board_view_tests_to_pos_gamecontroller, graphify_out_memory_query_20260926_072013_3a4a3fd3_yes_follow_these_paths_board_tests [EXTRACTED 1.00]
- **Move Log Pipeline** — graphify_out_memory_query_20260926_072050_3361236b_yes_follow_move_submission, graphify_out_memory_query_20260926_072050_3361236b_yes_follow_position_move, graphify_out_memory_query_20260926_072050_3361236b_yes_follow_move_history, graphify_out_memory_query_20260926_072050_3361236b_yes_follow_move_log_tests [EXTRACTED 1.00]

## Communities (25 total, 8 thin omitted)

### Community 0 - "GameController"
Cohesion: 0.12
Nodes (12): SimpleEngine, GameController, Board, Move, Score, test_controller_accepts_moves_from_any_caller(), test_history_reuses_analysis_without_loading_or_engine_calls(), test_move_analysis_reuses_played_option_and_preserves_mate_score() (+4 more)

### Community 1 - "board.py"
Cohesion: 0.13
Nodes (19): Piece, stockfish_path(), latest_game_evaluations(), latest_game_players(), Path, Return each logged position as a balance percentage: Black -100 to White +100., lock_window_aspect_ratio(), main() (+11 more)

### Community 2 - ".sync"
Cohesion: 0.07
Nodes (9): Move, write_game_log(), Board, Move, PieceType, Square, Keep the prev/next tab arrows in sync with the currently selected tab., test_save_game_records_jev_confidence_and_evaluation_in_saved_copy() (+1 more)

### Community 3 - "test_board.py"
Cohesion: 0.06
Nodes (72): confidence_chart_svg(), evaluation_chart_svg(), Return an SVG chart of Jev's confidence (0=0% to 1=100%) at each move it played., build_page(), game_snapshot(), page(), saved_game(), BoardView (+64 more)

### Community 4 - "build_series"
Cohesion: 0.17
Nodes (16): build_series(), Decision, is_mate_score(), jev_balance(), jev_color(), jev_moves(), played_mate_side(), played_pawn_eval() (+8 more)

### Community 5 - "GameSeries"
Cohesion: 0.13
Nodes (22): _axis_title(), _final_marker(), game_handles_labels(), GameSeries, _glow_line(), _legend(), _panel_footer(), _panel_header() (+14 more)

### Community 6 - "Position"
Cohesion: 0.08
Nodes (17): Outcome, Position, Board, PieceType, Square, test_all_promotion_choices_are_legal(), test_check_checkmate_stalemate_and_draw_status(), test_claimable_and_automatic_draws() (+9 more)

### Community 7 - "test_plot_jev_analysis.py"
Cohesion: 0.11
Nodes (30): capture_render(), jev_move(), pawn_series(), plots(), fixture, Path, Load scripts/plot_jev_analysis.py as a module without running its main()., Run a plot call while keeping a handle to the rendered figure open. (+22 more)

### Community 8 - "BoardView Interaction Flow"
Cohesion: 0.16
Nodes (14): Chess AI GUI Separation, Scoped GUI Updates, BoardView Tests, BoardView Interaction Flow, Position, Board Rendering and Controls, BoardView Sync, Move History Formatting (+6 more)

### Community 9 - "test_linux_support.py"
Cohesion: 0.40
Nodes (3): parametrize, test_setup_platform_dependencies(), test_stockfish_discovery()

### Community 10 - "mock_stockfish"
Cohesion: 0.50
Nodes (3): mock_stockfish(), fixture, MonkeyPatch

### Community 11 - "ChessWithJev"
Cohesion: 0.33
Nodes (6): ChessWithJev, Export PGN, Jev, Move Analysis, Setup Script, Stockfish

### Community 19 - "write_pgn"
Cohesion: 0.13
Nodes (19): Color, export_pgn(), Board, Path, write_pgn(), prevent_game_log_writes(), fixture, MonkeyPatch (+11 more)

### Community 20 - "correlation"
Cohesion: 0.18
Nodes (12): confidence_cpl_points(), correlation(), load_game_records(), main(), print_summary(), Path, Load gamelog/rec JSON records ordered by file name; raise when none exist., Spearman rank correlation (average ranks for ties), -1..1; NaN for constant… (+4 more)

### Community 21 - "plot_jev_analysis.py"
Cohesion: 0.20
Nodes (9): binned_medians(), _import_matplotlib(), pawn_tick_step(), pawn_zero_fraction(), Generate analysis plots for recorded Jev vs Stockfish games. Reads every game…, Split by x into equal-count ordered chunks; return (bin centers, medians of y)., Integer pawn gridline spacing keeping ~13 or fewer ticks on the eval axis., Axes-fraction height where the 0-pawn line sits between the axis bounds. Plot 2… (+1 more)

### Community 22 - "centipawn_loss"
Cohesion: 0.20
Nodes (10): centipawn_loss(), is_mate_driven(), mate_distance(), rank1_scores(), Engine score dict to centipawns; mate scores as +/- (10000 - 100*|n|) cp.…, Signed mate distance (plies to mate, 0 for mate_given); None when not mate-…, The rank-1 top-move's score dict and the played move's score dict., Best evaluated move minus played move (White perspective), floored at 0. The… (+2 more)

### Community 24 - "test_analysis_state.py"
Cohesion: 0.24
Nodes (16): best_move_position(), Apply the best alternative to the actual position before the last move., analysis_snapshot(), decode_score(), encode_score(), Score, restore_analysis(), parametrize (+8 more)

## Knowledge Gaps
- **12 isolated node(s):** `$schema`, `setup.sh script`, `Export PGN`, `Move Analysis`, `Setup Script` (+7 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 101 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Work-memory lessons

**Preferred sources** — corroborated by past sessions; start here.
- `BoardView` (3× useful, score=2.902267956) _(code changed — re-verify)_

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `BoardView` connect `test_board.py` to `GameController`, `board.py`, `.sync`, `Position`, `write_pgn`?**
  _High betweenness centrality (0.163) - this node is a cross-community bridge._
- **Why does `Position` connect `Position` to `GameController`, `board.py`, `test_board.py`, `write_pgn`?**
  _High betweenness centrality (0.062) - this node is a cross-community bridge._
- **Why does `GameController` connect `GameController` to `write_pgn`, `board.py`, `test_board.py`, `Position`?**
  _High betweenness centrality (0.051) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `BoardView` (e.g. with `game_snapshot()` and `GameController`) actually correct?**
  _`BoardView` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Are the 3 inferred relationships involving `Position` (e.g. with `GameController` and `build_page()`) actually correct?**
  _`Position` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Are the 5 inferred relationships involving `GameController` (e.g. with `Position` and `BoardView`) actually correct?**
  _`GameController` has 5 INFERRED edges - model-reasoned connections that need verification._
- **Are the 5 inferred relationships involving `write_game_log()` (e.g. with `.analyse_position()` and `.save_game()`) actually correct?**
  _`write_game_log()` has 5 INFERRED edges - model-reasoned connections that need verification._