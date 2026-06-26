from __future__ import annotations

from typing import Protocol

from pydantic import BaseModel

from ai_chess_benchmark.game.models import GameState


class AgentMetadata(BaseModel):
    id: str
    name: str
    description: str
    advertised_elo: int | None = None
    deterministic: bool = True
    source: str = "local"
    installed: bool = True


class AgentMove(BaseModel):
    agent_id: str
    game_id: str
    ply: int
    move: str


class ChessAgent(Protocol):
    metadata: AgentMetadata

    def select_move(self, state: GameState) -> str:
        """Return a legal move in UCI notation."""
