"""Deterministic chess agents."""

from ai_chess_benchmark.agents.deterministic import (
    MaterialGreedyAgent,
    SeededRandomAgent,
    ShallowMinimaxAgent,
)
from ai_chess_benchmark.agents.registry import AgentRegistry, default_registry

__all__ = [
    "AgentRegistry",
    "MaterialGreedyAgent",
    "SeededRandomAgent",
    "ShallowMinimaxAgent",
    "default_registry",
]
