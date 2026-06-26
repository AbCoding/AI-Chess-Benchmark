from ai_chess_benchmark.agents.registry import default_registry
from ai_chess_benchmark.agents.uci import build_patricia_agents
from ai_chess_benchmark.game.service import GameService


def test_default_agents_are_registered() -> None:
    agent_ids = {metadata.id for metadata in default_registry.list_agents()}

    assert {"seeded_random", "material_greedy", "shallow_minimax"} <= agent_ids


def test_agents_return_legal_moves() -> None:
    service = GameService()
    created = service.create_game()
    state = service.get_state(created.game_id)

    for metadata in default_registry.list_agents():
        if metadata.source != "local":
            continue
        move = default_registry.select_move(metadata.id, state)
        assert move.move in state.legal_moves


def test_seeded_random_agent_is_stable_for_same_state() -> None:
    service = GameService()
    created = service.create_game()
    state = service.get_state(created.game_id)

    first = default_registry.select_move("seeded_random", state)
    second = default_registry.select_move("seeded_random", state)

    assert first.move == second.move


def test_patricia_agents_cover_requested_elo_range(tmp_path) -> None:
    engine = tmp_path / "patricia"
    engine.write_text("#!/bin/sh\n")

    agents = build_patricia_agents(engine)
    metadata = [agent.metadata for agent in agents]

    assert len(metadata) == 16
    assert metadata[0].id == "patricia_500"
    assert metadata[-1].id == "patricia_2000"
    assert [item.advertised_elo for item in metadata] == list(range(500, 2001, 100))
    assert {item.source for item in metadata} == {"Patricia"}
