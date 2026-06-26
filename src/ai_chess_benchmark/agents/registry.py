from __future__ import annotations

from ai_chess_benchmark.agents.base import AgentMetadata, AgentMove, ChessAgent
from ai_chess_benchmark.agents.deterministic import (
    MaterialGreedyAgent,
    SeededRandomAgent,
    ShallowMinimaxAgent,
)
from ai_chess_benchmark.agents.uci import build_patricia_agents
from ai_chess_benchmark.game.models import GameState


class AgentRegistry:
    def __init__(self, agents: list[ChessAgent] | None = None) -> None:
        self._agents: dict[str, ChessAgent] = {}
        for agent in agents or []:
            self.register(agent)

    def register(self, agent: ChessAgent) -> None:
        self._agents[agent.metadata.id] = agent

    def list_agents(self) -> list[AgentMetadata]:
        return [agent.metadata for agent in self._agents.values()]

    def get(self, agent_id: str) -> ChessAgent:
        try:
            return self._agents[agent_id]
        except KeyError as exc:
            raise KeyError(f"Unknown agent id: {agent_id}") from exc

    def select_move(self, agent_id: str, state: GameState) -> AgentMove:
        agent = self.get(agent_id)
        return AgentMove(
            agent_id=agent_id,
            game_id=state.game_id,
            ply=state.ply,
            move=agent.select_move(state),
        )


default_registry = AgentRegistry(
    [
        SeededRandomAgent(seed=0),
        MaterialGreedyAgent(),
        ShallowMinimaxAgent(),
        *build_patricia_agents(),
    ]
)
