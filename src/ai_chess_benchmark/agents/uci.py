from __future__ import annotations

import os
from pathlib import Path

import chess
import chess.engine

from ai_chess_benchmark.agents.base import AgentMetadata
from ai_chess_benchmark.game.models import GameState


PATRICIA_ELO_RANGE = range(500, 2001, 100)
PATRICIA_ENV_VAR = "AI_CHESS_BENCHMARK_PATRICIA_PATH"


class UciEngineAgent:
    def __init__(
        self,
        *,
        metadata: AgentMetadata,
        engine_path: Path,
        uci_options: dict[str, object] | None = None,
        move_time_seconds: float = 0.1,
    ) -> None:
        self.metadata = metadata
        self.engine_path = engine_path
        self.uci_options = uci_options or {}
        self.move_time_seconds = move_time_seconds

    def select_move(self, state: GameState) -> str:
        if not self.engine_path.exists():
            raise ValueError(f"Engine executable is not installed: {self.engine_path}")

        board = chess.Board(state.fen)
        with chess.engine.SimpleEngine.popen_uci(str(self.engine_path)) as engine:
            if self.uci_options:
                engine.configure(self.uci_options)
            result = engine.play(board, chess.engine.Limit(time=self.move_time_seconds))

        if result.move is None:
            raise ValueError("UCI engine did not return a move.")
        return result.move.uci()


def patricia_default_path() -> Path:
    configured = os.getenv(PATRICIA_ENV_VAR)
    if configured:
        return Path(configured).expanduser()
    return Path.cwd() / "engines" / "patricia" / "patricia"


def build_patricia_agents(engine_path: Path | None = None) -> list[UciEngineAgent]:
    path = engine_path or patricia_default_path()
    if not path.exists():
        return []

    return [
        UciEngineAgent(
            metadata=AgentMetadata(
                id=f"patricia_{elo}",
                name=f"Patricia {elo}",
                description=(
                    "Patricia UCI engine calibrated with UCI_LimitStrength and "
                    f"UCI_Elo={elo}."
                ),
                advertised_elo=elo,
                deterministic=True,
                source="Patricia",
                installed=True,
            ),
            engine_path=path,
            uci_options={"UCI_LimitStrength": True, "UCI_Elo": elo},
        )
        for elo in PATRICIA_ELO_RANGE
    ]
