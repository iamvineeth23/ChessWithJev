# Graph Report - ChessWithJev  (2026-11-01)

## Corpus Check
- 24 files · ~85,599 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 400 nodes · 878 edges · 20 communities (13 shown, 7 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 34 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `bb4c66ed`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- GameController
- board.py
- .sync
- test_board.py
- test_analysis_state.py
- plot_jev_analysis.py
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
- write_game_log

## God Nodes (most connected - your core abstractions)
1. `BoardView` - 114 edges
2. `Position` - 39 edges
3. `GameController` - 30 edges
4. `write_game_log()` - 17 edges
5. `jev_move()` - 16 edges
6. `GameSeries` - 15 edges
7. `plot_evaluations()` - 14 edges
8. `plot_confidence_loss()` - 14 edges
9. `build_page()` - 14 edges
10. `restore_analysis()` - 13 edges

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

## Communities (20 total, 7 thin omitted)

### Community 0 - "GameController"
Cohesion: 0.12
Nodes (12): SimpleEngine, GameController, Board, Move, Score, test_controller_accepts_moves_from_any_caller(), test_history_reuses_analysis_without_loading_or_engine_calls(), test_move_analysis_reuses_played_option_and_preserves_mate_score() (+4 more)

### Community 1 - "board.py"
Cohesion: 0.12
Nodes (23): Piece, stockfish_path(), evaluation_chart_svg(), latest_game_evaluations(), latest_game_players(), Path, Return each logged position as a balance percentage: Black -100 to White +100., lock_window_aspect_ratio() (+15 more)

### Community 2 - ".sync"
Cohesion: 0.08
Nodes (5): Board, Move, PieceType, Square, Keep the prev/next tab arrows in sync with the currently selected tab.

### Community 3 - "test_board.py"
Cohesion: 0.05
Nodes (75): confidence_chart_svg(), Return an SVG chart of Jev's confidence (0=0% to 1=100%) at each move it played., build_page(), game_snapshot(), page(), saved_game(), BoardView, move_log_text() (+67 more)

### Community 4 - "test_analysis_state.py"
Cohesion: 0.24
Nodes (16): best_move_position(), Apply the best alternative to the actual position before the last move., analysis_snapshot(), decode_score(), encode_score(), Score, restore_analysis(), parametrize (+8 more)

### Community 5 - "plot_jev_analysis.py"
Cohesion: 0.05
Nodes (68): _axis_title(), binned_medians(), build_series(), centipawn_loss(), confidence_cpl_points(), correlation(), Decision, _final_marker() (+60 more)

### Community 6 - "Position"
Cohesion: 0.08
Nodes (17): Outcome, Position, Board, PieceType, Square, test_all_promotion_choices_are_legal(), test_check_checkmate_stalemate_and_draw_status(), test_claimable_and_automatic_draws() (+9 more)

### Community 7 - "test_plot_jev_analysis.py"
Cohesion: 0.14
Nodes (24): jev_move(), plots(), fixture, Path, Load scripts/plot_jev_analysis.py as a module without running its main()., Minimal game record with Jev on one side and Stockfish on the other., record(), stockfish_move() (+16 more)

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

### Community 19 - "write_game_log"
Cohesion: 0.18
Nodes (16): Color, export_pgn(), Board, Move, Path, write_game_log(), write_pgn(), Path (+8 more)

## Knowledge Gaps
- **12 isolated node(s):** `$schema`, `setup.sh script`, `Export PGN`, `Move Analysis`, `Setup Script` (+7 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 96 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Work-memory lessons

**Preferred sources** — corroborated by past sessions; start here.
- `BoardView` (3× useful, score=2.902267956) _(code changed — re-verify)_

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `BoardView` connect `test_board.py` to `GameController`, `board.py`, `.sync`, `Position`, `write_game_log`?**
  _High betweenness centrality (0.172) - this node is a cross-community bridge._
- **Why does `Position` connect `Position` to `GameController`, `board.py`, `test_board.py`, `write_game_log`?**
  _High betweenness centrality (0.065) - this node is a cross-community bridge._
- **Why does `GameController` connect `GameController` to `board.py`, `test_board.py`, `Position`?**
  _High betweenness centrality (0.053) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `BoardView` (e.g. with `game_snapshot()` and `GameController`) actually correct?**
  _`BoardView` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Are the 3 inferred relationships involving `Position` (e.g. with `GameController` and `build_page()`) actually correct?**
  _`Position` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Are the 5 inferred relationships involving `GameController` (e.g. with `Position` and `BoardView`) actually correct?**
  _`GameController` has 5 INFERRED edges - model-reasoned connections that need verification._
- **Are the 5 inferred relationships involving `write_game_log()` (e.g. with `.analyse_position()` and `.save_game()`) actually correct?**
  _`write_game_log()` has 5 INFERRED edges - model-reasoned connections that need verification._