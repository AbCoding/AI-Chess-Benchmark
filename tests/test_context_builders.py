from ai_chess_benchmark.context.builders import ContextBuilder
from ai_chess_benchmark.game.service import GameService


def test_combined_context_contains_board_and_history() -> None:
    service = GameService()
    created = service.create_game()
    service.submit_move(created.game_id, "e2e4")
    state = service.get_state(created.game_id)

    context = ContextBuilder().build(state, "combined")

    assert context.mode == "combined"
    assert context.content["board"]["turn"] == "black"
    assert "e7e5" in context.content["board"]["legal_moves"]
    assert context.content["move_history"]["moves_uci"] == ["e2e4"]
    assert context.content["move_history"]["moves_san"] == ["e4"]


def test_move_history_context_is_deterministic() -> None:
    service = GameService()
    created = service.create_game()
    state = service.get_state(created.game_id)
    builder = ContextBuilder()

    assert builder.build(state, "move_history") == builder.build(state, "move_history")
