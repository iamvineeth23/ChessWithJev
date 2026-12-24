import json
from email import policy
from email.parser import BytesParser
from functools import partial
from pathlib import Path
from struct import unpack
from types import SimpleNamespace
from unittest.mock import MagicMock

import chess
import chess.svg
import httpx2
import pytest
from resvg_py import svg_to_bytes
from typesafe_sdk import TypeSafeClient

from src.game import controller, log


def test_jev_sends_current_fen_and_board_png(monkeypatch: pytest.MonkeyPatch) -> None:
    game = controller.GameController()
    board = game.position.board
    for san in ('e4', 'd5', 'exd5'):
        board.push_san(san)
    fen = 'rnbqkbnr/ppp1pppp/8/3P4/8/8/PPPP1PPP/RNBQKBNR b KQkq - 0 2'
    expected_board = chess.svg.board(
        chess.Board(fen), orientation=chess.WHITE, coordinates=False, size=512,
    )

    def handle(request: httpx2.Request) -> httpx2.Response:
        assert request.headers['TypeSafe-Danger-Zone-Images'] == 'true'
        mime_headers = f"Content-Type: {request.headers['Content-Type']}\r\n\r\n"
        message = BytesParser(policy=policy.default).parsebytes(mime_headers.encode() + request.content)
        parts = {part.get_param('name', header='Content-Disposition'): part for part in message.iter_parts()}
        assert len(parts) == 2
        payload = json.loads(parts['request'].get_payload(decode=True))
        assert payload['state']['fen'] == fen
        assert payload['state']['pgn'] == '1. e4 d5 2. exd5 *'
        assert payload['questions']['move']['instructions'] == (
            'You are playing chess as Black.\n\n'
            'Choose the best legal move for your side to maximize your chances of winning, or drawing if a win is not possible, based on the current position in `fen`.\n\n'
            'Use `pgn` to review the moves played so far, and `board_image` to visualize the current position, with White at the bottom.'
        )
        asset = payload['assets'][payload['state']['board_image']]
        assert asset['type'] == 'image'
        image = parts[asset['part']]
        assert image.get_content_type() == 'image/png'
        png = image.get_payload(decode=True)
        assert png[:8] == b'\x89PNG\r\n\x1a\n'
        assert unpack('>II', png[16:24]) == (512, 512)
        assert png == svg_to_bytes(svg_string=expected_board)
        return httpx2.Response(200, json={
            'model': 'jev-1.14.0',
            'usage': {},
            'answers': {'move': {
                'type': 'choice', 'choice': 'd8d5', 'confidence': .8, 'probabilities': {'d8d5': 1.0},
            }},
        })

    monkeypatch.setenv('JEV_API_KEY', 'test-key')
    monkeypatch.setattr(controller, 'TypeSafeClient', partial(
        TypeSafeClient, transport=httpx2.MockTransport(handle), compression=False,
    ))
    assert game.play_jev_move()
    assert board.peek() == chess.Move.from_uci('d8d5')


def test_debug_keeps_three_latest_jev_images(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    records = tmp_path / 'gamelog' / 'rec'
    monkeypatch.setattr(log, 'RECORDS_DIR', records)
    monkeypatch.setenv('JEV_API_KEY', 'test-key')
    game = controller.GameController()
    submitted = []
    moves = iter(('e2e4', 'e7e5', 'g1f3', 'b8c6', 'f1b5', 'a7a6'))

    def choose(*, state, questions, extra_headers):
        submitted.append(state['board_image'].data)
        move = next(moves)
        return SimpleNamespace(answers={
            'move': SimpleNamespace(choice=move, confidence=1.0, probabilities={move: 1.0}),
        })

    client = MagicMock()
    client.__enter__.return_value = client
    client.system_one.side_effect = choose
    monkeypatch.setattr(controller, 'TypeSafeClient', lambda **kwargs: client)

    monkeypatch.setattr(controller.sys, 'argv', ['chess'])
    assert game.play_jev_move()
    assert not records.exists()

    monkeypatch.setattr(controller.sys, 'argv', ['chess', '-d'])
    assert game.play_jev_move()
    unrelated = records / 'saved-game.json'
    unrelated.write_text('{}')
    for _ in range(4):
        # A new controller can continue the same rotation, including after a restart.
        game = controller.GameController(game.position)
        assert game.play_jev_move()
        slots = list(records.glob('*.png'))
        assert sorted(path.read_bytes() for path in slots) == sorted(submitted[max(1, len(submitted) - 3):])
    assert unrelated.read_text() == '{}'


def test_game_log_preserves_submitted_jev_move_order(monkeypatch, tmp_path, capsys):
    from src.ui.board import BoardView, game_snapshot, saved_game
    from src.ui.analysis_state import restore_analysis

    view = BoardView(white='human', black='jev')
    monkeypatch.setattr(controller.sys, 'argv', ['chess', '-d'])
    monkeypatch.setattr(controller, 'write_jev_debug_image', lambda _: None)
    assert view.controller.play(chess.Move.from_uci('e2e4'))
    natural_order = [view.position.board.san(move) for move in view.position.board.legal_moves]
    submitted = []

    def handle(request):
        mime_headers = f"Content-Type: {request.headers['Content-Type']}\r\n\r\n"
        message = BytesParser(policy=policy.default).parsebytes(mime_headers.encode() + request.content)
        part = next(part for part in message.iter_parts()
                    if part.get_param('name', header='Content-Disposition') == 'request')
        payload = json.loads(part.get_payload(decode=True))
        submitted.extend(payload['questions']['move']['criteria'].values())
        return httpx2.Response(200, json={
            'model': 'jev-1.14.0', 'usage': {},
            'answers': {'move': {'type': 'choice', 'choice': 'e7e5',
                                 'confidence': .8, 'probabilities': {'e7e5': 1.0}}},
        })

    monkeypatch.setenv('JEV_API_KEY', 'test-key')
    monkeypatch.setattr(controller.random, 'shuffle', lambda moves: moves.reverse())
    monkeypatch.setattr(controller, 'TypeSafeClient', partial(
        TypeSafeClient, transport=httpx2.MockTransport(handle), compression=False,
    ))
    monkeypatch.setattr(log, 'Path', lambda _: tmp_path / 'repo' / 'src' / 'game' / 'log.py')
    assert view.automatic_step()
    assert submitted == natural_order[::-1]
    output = capsys.readouterr().out.splitlines()
    assert output[:3] == ['Human: e4', f'Jev legal moves: {submitted}', 'Jev: e5']
    assert len(output) == 4
    board = view.position.board
    assert output[3] == str([board.san(move) for move in board.legal_moves])

    # Retain the actual request order even when the move is undone and restored later.
    assert view.position.undo()
    snapshot = json.loads(json.dumps(game_snapshot(view)))
    restored = saved_game({'game': snapshot})
    restored_view = BoardView(position=restored[0], white='human', black='jev')
    restore_analysis(restored_view, snapshot['analysis'])
    assert restored_view.position.redo()

    path = log.write_game_log(restored_view.position.board, restored_view.players,
                              restored_view.stockfish_elos, lambda _: .5,
                              jev_legal_moves=restored_view.controller.jev_legal_moves)
    moves = json.loads(path.read_text())['moves']
    initial = chess.Board()
    assert moves[0]['legal_moves'] == [initial.san(move) for move in initial.legal_moves]
    assert moves[1]['legal_moves'] == submitted
