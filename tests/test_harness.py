from ai_chess_benchmark.game.service import GameService
from ai_chess_benchmark.harness.providers import FakeLlmProvider
from ai_chess_benchmark.harness.service import LlmHarness


def test_harness_retries_after_illegal_move() -> None:
    service = GameService()
    created = service.create_game()
    provider = FakeLlmProvider(scripted_moves=["e2e5", "e2e4"])

    result = LlmHarness(service).run_turn(
        game_id=created.game_id,
        provider=provider,
        system_prompt="Play chess.",
        max_illegal_retries=1,
    )

    assert result.final_success is True
    assert result.final_move == "e2e4"
    assert [attempt.success for attempt in result.attempts] == [False, True]
    assert service.get_state(created.game_id).move_history_uci == ["e2e4"]


def test_harness_stops_after_retry_limit() -> None:
    service = GameService()
    created = service.create_game()
    provider = FakeLlmProvider(scripted_moves=["e2e5", "e2e6"])

    result = LlmHarness(service).run_turn(
        game_id=created.game_id,
        provider=provider,
        system_prompt="Play chess.",
        max_illegal_retries=1,
    )

    assert result.final_success is False
    assert result.final_move is None
    assert len(result.attempts) == 2
    assert service.get_state(created.game_id).ply == 0
