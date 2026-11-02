# Graph Report - ChessWithJev  (2026-11-01)

## Corpus Check
- 24 files · ~82,465 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 387 nodes · 850 edges · 23 communities (16 shown, 7 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 34 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `bb4c66ed`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- GameController
- board_view.py
- BoardView
- test_board.py
- board.py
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
- MonkeyPatch
- .move
- lock_window_aspect_ratio
- square_name

## God Nodes (most connected - your core abstractions)
1. `BoardView` - 114 edges
2. `Position` - 39 edges
3. `GameController` - 30 edges
4. `write_game_log()` - 17 edges
5. `GameSeries` - 14 edges
6. `plot_confidence_loss()` - 14 edges
7. `build_page()` - 14 edges
8. `restore_analysis()` - 13 edges
9. `jev_move()` - 13 edges
10. `plot_confidence()` - 12 edges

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

## Communities (23 total, 7 thin omitted)

### Community 0 - "GameController"
Cohesion: 0.13
Nodes (11): SimpleEngine, GameController, Board, Move, Score, test_controller_accepts_moves_from_any_caller(), test_move_analysis_reuses_played_option_and_preserves_mate_score(), test_stockfish_analysis_uses_full_strength_between_elo_limited_turns() (+3 more)

### Community 1 - "board_view.py"
Cohesion: 0.08
Nodes (32): Color, Piece, export_pgn(), Board, Move, Path, write_game_log(), write_pgn() (+24 more)

### Community 2 - "BoardView"
Cohesion: 0.06
Nodes (34): BoardView, move_history(), move_history_lines(), Board, Move, PieceType, Square, Keep the prev/next tab arrows in sync with the currently selected tab. (+26 more)

### Community 3 - "test_board.py"
Cohesion: 0.09
Nodes (27): parametrize, test_all_player_combinations_apply_each_move_before_async_analysis(), test_automatic_turn_continues_and_logs_after_render_timeout(), test_automatic_turn_handles_changes_while_analysis_is_pending(), test_board_opens_native_window(), test_click_move_log_previews_board_and_analysis(), test_clicks_move_only_legal_pieces(), test_computer_game_resumes_from_live_position_while_viewing_history() (+19 more)

### Community 4 - "board.py"
Cohesion: 0.14
Nodes (25): best_move_position(), Apply the best alternative to the actual position before the last move., stockfish_path(), analysis_snapshot(), decode_score(), encode_score(), Score, restore_analysis() (+17 more)

### Community 5 - "plot_jev_analysis.py"
Cohesion: 0.06
Nodes (60): _axis_title(), binned_medians(), build_series(), centipawn_loss(), confidence_cpl_points(), correlation(), Decision, _final_marker() (+52 more)

### Community 6 - "Position"
Cohesion: 0.09
Nodes (13): Outcome, Position, Board, test_all_promotion_choices_are_legal(), test_check_checkmate_stalemate_and_draw_status(), test_claimable_and_automatic_draws(), test_debug_prints_legal_moves_after_each_move(), test_initial_analysis_does_not_block_building_the_game() (+5 more)

### Community 7 - "test_plot_jev_analysis.py"
Cohesion: 0.15
Nodes (21): jev_move(), plots(), fixture, Path, Load scripts/plot_jev_analysis.py as a module without running its main()., Minimal game record with Jev on one side and Stockfish on the other., record(), stockfish_move() (+13 more)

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

### Community 19 - "MonkeyPatch"
Cohesion: 0.20
Nodes (12): prevent_game_log_writes(), fixture, MonkeyPatch, Path, test_analysis_without_a_completed_log_shows_the_requested_warning(), test_completed_game_logs_use_latest_or_saved_paths(), test_export_pgn_and_move_log_button_use_the_live_board(), test_game_log_records_jev_confidence_for_jev_moves() (+4 more)

### Community 20 - ".move"
Cohesion: 0.33
Nodes (4): PieceType, Square, test_move_updates_only_changed_squares(), test_random_black_move_uses_legal_moves_and_stops_at_game_end()

### Community 21 - "lock_window_aspect_ratio"
Cohesion: 0.67
Nodes (3): lock_window_aspect_ratio(), main(), test_native_window_keeps_its_starting_aspect_ratio()

### Community 22 - "square_name"
Cohesion: 0.67
Nodes (3): square_name(), test_square_coordinates(), test_starting_pieces()

## Knowledge Gaps
- **12 isolated node(s):** `$schema`, `setup.sh script`, `Export PGN`, `Move Analysis`, `Setup Script` (+7 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 91 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Work-memory lessons

**Preferred sources** — corroborated by past sessions; start here.
- `BoardView` (3× useful, score=2.902267956) _(code changed — re-verify)_

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `BoardView` connect `BoardView` to `GameController`, `board_view.py`, `test_board.py`, `board.py`, `Position`, `MonkeyPatch`, `.move`?**
  _High betweenness centrality (0.183) - this node is a cross-community bridge._
- **Why does `Position` connect `Position` to `GameController`, `board_view.py`, `BoardView`, `test_board.py`, `board.py`, `MonkeyPatch`, `.move`, `lock_window_aspect_ratio`, `square_name`?**
  _High betweenness centrality (0.069) - this node is a cross-community bridge._
- **Why does `GameController` connect `GameController` to `board_view.py`, `BoardView`, `test_board.py`, `board.py`, `Position`, `MonkeyPatch`, `.move`?**
  _High betweenness centrality (0.057) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `BoardView` (e.g. with `game_snapshot()` and `GameController`) actually correct?**
  _`BoardView` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Are the 3 inferred relationships involving `Position` (e.g. with `GameController` and `build_page()`) actually correct?**
  _`Position` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Are the 5 inferred relationships involving `GameController` (e.g. with `Position` and `BoardView`) actually correct?**
  _`GameController` has 5 INFERRED edges - model-reasoned connections that need verification._
- **Are the 5 inferred relationships involving `write_game_log()` (e.g. with `.analyse_position()` and `.save_game()`) actually correct?**
  _`write_game_log()` has 5 INFERRED edges - model-reasoned connections that need verification._