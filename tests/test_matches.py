from fastapi.testclient import TestClient

from ai_chess_benchmark.main import app


client = TestClient(app)


def test_human_vs_deterministic_match_auto_advances_bot() -> None:
    response = client.post(
        "/matches",
        json={
            "white": {"kind": "human", "name": "Human"},
            "black": {
                "kind": "deterministic_agent",
                "agent_id": "material_greedy",
                "name": "Greedy",
            },
        },
    )
    assert response.status_code == 201
    match_id = response.json()["match_id"]

    move = client.post(
        f"/matches/{match_id}/human-move",
        json={"move": "e2e4", "auto_advance": True, "max_auto_plies": 1},
    )

    assert move.status_code == 200
    payload = move.json()
    assert payload["move_result"]["success"] is True
    assert payload["state"]["state"]["ply"] == 2
    assert payload["state"]["waiting_for_human"] is True
    assert len(payload["state"]["events"]) == 2


def test_bot_vs_bot_match_advances_multiple_plies() -> None:
    response = client.post(
        "/matches",
        json={
            "white": {"kind": "deterministic_agent", "agent_id": "seeded_random"},
            "black": {"kind": "llm_agent"},
        },
    )
    assert response.status_code == 201
    match_id = response.json()["match_id"]

    advanced = client.post(f"/matches/{match_id}/advance", params={"max_plies": 4})

    assert advanced.status_code == 200
    payload = advanced.json()
    assert payload["advanced_plies"] == 4
    assert payload["state"]["state"]["ply"] == 4
    assert payload["state"]["waiting_for_human"] is False


def test_human_move_rejected_when_bot_to_move() -> None:
    response = client.post(
        "/matches",
        json={
            "white": {"kind": "deterministic_agent", "agent_id": "seeded_random"},
            "black": {"kind": "human"},
        },
    )
    match_id = response.json()["match_id"]

    move = client.post(f"/matches/{match_id}/human-move", json={"move": "e2e4"})

    assert move.status_code == 409


def test_gui_index_is_served() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert "AI Chess Benchmark" in response.text
    assert "New Match" in response.text
    assert "Agent Elo" in response.text
    assert "Patricia by Elo" in response.text
    assert "Fast Forward" in response.text
    assert "♚" in response.text
