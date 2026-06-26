from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from ai_chess_benchmark.agents.base import AgentMetadata, AgentMove
from ai_chess_benchmark.agents.download import install_patricia
from ai_chess_benchmark.agents.registry import AgentRegistry, default_registry
from ai_chess_benchmark.agents.uci import build_patricia_agents, patricia_default_path
from ai_chess_benchmark.api.game_routes import game_service
from ai_chess_benchmark.game.service import GameNotFoundError, InvalidPlyError

router = APIRouter(prefix="/agents", tags=["agents"])
agent_registry: AgentRegistry = default_registry


@router.get("", response_model=list[AgentMetadata])
def list_agents() -> list[AgentMetadata]:
    return agent_registry.list_agents()


@router.post("/downloads/patricia", response_model=list[AgentMetadata])
def download_patricia_agents() -> list[AgentMetadata]:
    try:
        engine_path = install_patricia(patricia_default_path().parent)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    for agent in build_patricia_agents(engine_path):
        agent_registry.register(agent)
    return agent_registry.list_agents()


@router.get("/{agent_id}/move", response_model=AgentMove)
def select_agent_move(
    agent_id: str,
    game_id: str = Query(description="Game id to inspect."),
    ply: int | None = Query(default=None, ge=0, description="Optional historical ply index."),
) -> AgentMove:
    try:
        state = game_service.get_state(game_id, ply)
        return agent_registry.select_move(agent_id, state)
    except GameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InvalidPlyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
