from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


Color = Literal["white", "black"]
GameResult = Literal[
    "active",
    "checkmate",
    "stalemate",
    "insufficient_material",
    "threefold_repetition",
    "seventyfive_moves",
    "fivefold_repetition",
    "fifty_moves",
    "variant_win",
    "variant_loss",
    "variant_draw",
]


class CreateGameRequest(BaseModel):
    initial_fen: str | None = Field(
        default=None,
        description="Optional FEN position. Defaults to the standard chess starting position.",
    )


class MoveRequest(BaseModel):
    move: str = Field(description="Move in UCI notation, for example e2e4 or e7e8q.")
    actor: str = Field(default="player", description="Identifier for the move source.")


class MoveResult(BaseModel):
    game_id: str
    success: bool
    ply: int
    move: str
    san: str | None = None
    error_code: str | None = None
    error_message: str | None = None


class PieceInfo(BaseModel):
    square: str
    piece: str
    color: Color


class GameState(BaseModel):
    game_id: str
    ply: int
    fen: str
    turn: Color
    legal_moves: list[str]
    move_history_uci: list[str]
    move_history_san: list[str]
    pieces: list[PieceInfo]
    is_check: bool
    is_checkmate: bool
    is_stalemate: bool
    result: GameResult
    winner: Color | None = None


class GameCreated(BaseModel):
    game_id: str
    state: GameState
