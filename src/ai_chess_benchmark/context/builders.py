from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel

from ai_chess_benchmark.game.models import GameState


ContextMode = Literal["board_json", "move_history", "combined"]


class ContextRequest(BaseModel):
    mode: ContextMode = "combined"


class GameContext(BaseModel):
    mode: ContextMode
    content: dict[str, Any]


class ContextBuilder:
    def build(self, state: GameState, mode: ContextMode = "combined") -> GameContext:
        if mode == "board_json":
            content = self.board_json(state)
        elif mode == "move_history":
            content = self.move_history(state)
        elif mode == "combined":
            content = {
                "board": self.board_json(state),
                "move_history": self.move_history(state),
            }
        else:
            raise ValueError(f"Unsupported context mode: {mode}")

        return GameContext(mode=mode, content=content)

    def board_json(self, state: GameState) -> dict[str, Any]:
        return {
            "game_id": state.game_id,
            "ply": state.ply,
            "fen": state.fen,
            "turn": state.turn,
            "pieces": [piece.model_dump() for piece in state.pieces],
            "legal_moves": state.legal_moves,
            "is_check": state.is_check,
            "is_checkmate": state.is_checkmate,
            "is_stalemate": state.is_stalemate,
            "result": state.result,
            "winner": state.winner,
        }

    def move_history(self, state: GameState) -> dict[str, Any]:
        return {
            "game_id": state.game_id,
            "ply": state.ply,
            "turn": state.turn,
            "moves_uci": state.move_history_uci,
            "moves_san": state.move_history_san,
        }
