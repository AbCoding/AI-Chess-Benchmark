import pytest

from ai_chess_benchmark.game.service import GameService, InvalidMoveError, InvalidPlyError


def test_submit_legal_move_and_fetch_history() -> None:
    service = GameService()
    created = service.create_game()

    result = service.submit_move(created.game_id, "e2e4")
    current = service.get_state(created.game_id)
    initial = service.get_state(created.game_id, ply=0)

    assert result.success is True
    assert result.san == "e4"
    assert current.ply == 1
    assert current.move_history_uci == ["e2e4"]
    assert current.move_history_san == ["e4"]
    assert current.turn == "black"
    assert initial.ply == 0
    assert initial.move_history_uci == []


def test_rejects_illegal_move_without_advancing_ply() -> None:
    service = GameService()
    created = service.create_game()

    with pytest.raises(InvalidMoveError):
        service.submit_move(created.game_id, "e2e5")

    assert service.get_state(created.game_id).ply == 0


def test_rejects_out_of_range_history() -> None:
    service = GameService()
    created = service.create_game()

    with pytest.raises(InvalidPlyError):
        service.get_state(created.game_id, ply=1)
