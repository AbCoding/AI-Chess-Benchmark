from fastapi.testclient import TestClient

from ai_chess_benchmark.main import app


client = TestClient(app)


def test_game_api_move_and_history() -> None:
    created = client.post("/games", json={})
    assert created.status_code == 201
    game_id = created.json()["game_id"]

    move = client.post(f"/games/{game_id}/moves", json={"move": "e2e4"})
    assert move.status_code == 200
    assert move.json()["success"] is True

    current = client.get(f"/games/{game_id}/state")
    historical = client.get(f"/games/{game_id}/state", params={"ply": 0})

    assert current.json()["ply"] == 1
    assert current.json()["turn"] == "black"
    assert historical.json()["ply"] == 0


def test_game_api_illegal_move_feedback() -> None:
    game_id = client.post("/games", json={}).json()["game_id"]

    response = client.post(f"/games/{game_id}/moves", json={"move": "e2e5"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is False
    assert payload["error_code"] == "illegal_move"
    assert payload["ply"] == 0


def test_context_agent_and_harness_api() -> None:
    game_id = client.post("/games", json={}).json()["game_id"]

    context = client.get(f"/games/{game_id}/context", params={"mode": "board_json"})
    agents = client.get("/agents")
    agent_move = client.get("/agents/material_greedy/move", params={"game_id": game_id})
    harness = client.post(
        "/harness/turn",
        json={
            "game_id": game_id,
            "system_prompt": "Play chess.",
            "scripted_moves": ["e2e5", "e2e4"],
            "max_illegal_retries": 1,
        },
    )

    assert context.status_code == 200
    assert context.json()["mode"] == "board_json"
    assert agents.status_code == 200
    assert any(agent["id"] == "material_greedy" for agent in agents.json())
    assert agent_move.status_code == 200
    assert agent_move.json()["move"]
    assert harness.status_code == 200
    assert harness.json()["final_success"] is True


def test_patricia_download_endpoint_registers_elo_agents(tmp_path, monkeypatch) -> None:
    engine = tmp_path / "patricia"
    engine.write_text("#!/bin/sh\n")

    def fake_install_patricia(_install_dir):
        return engine

    monkeypatch.setattr(
        "ai_chess_benchmark.api.agent_routes.install_patricia",
        fake_install_patricia,
    )

    response = client.post("/agents/downloads/patricia")

    assert response.status_code == 200
    agent_ids = {agent["id"] for agent in response.json()}
    assert "patricia_500" in agent_ids
    assert "patricia_2000" in agent_ids
