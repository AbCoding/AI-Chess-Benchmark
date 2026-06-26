from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from ai_chess_benchmark.context.builders import ContextMode
from ai_chess_benchmark.game.models import Color, GameState, MoveResult


PlayerKind = Literal["human", "deterministic_agent", "llm_agent"]


class PlayerConfig(BaseModel):
    kind: PlayerKind = "human"
    name: str | None = None
    agent_id: str | None = Field(
        default=None,
        description="Required for deterministic agents. Ignored for human players.",
    )
    system_prompt: str = "You are a chess-playing AI. Choose one legal move in UCI notation."
    context_mode: ContextMode = "combined"
    scratchpad_enabled: bool = False
    max_illegal_retries: int = Field(default=2, ge=0, le=10)
    scripted_moves: list[str] = Field(
        default_factory=list,
        description="Fake LLM provider moves for deterministic local play.",
    )


class CreateMatchRequest(BaseModel):
    white: PlayerConfig = Field(default_factory=PlayerConfig)
    black: PlayerConfig = Field(
        default_factory=lambda: PlayerConfig(kind="deterministic_agent", agent_id="material_greedy")
    )
    initial_fen: str | None = None


class HumanMoveRequest(BaseModel):
    move: str
    auto_advance: bool = True
    max_auto_plies: int = Field(default=1, ge=0, le=200)


class MatchEvent(BaseModel):
    color: Color
    player_kind: PlayerKind
    player_name: str
    move: str | None
    success: bool
    message: str | None = None


class MatchState(BaseModel):
    match_id: str
    game_id: str
    white: PlayerConfig
    black: PlayerConfig
    current_player: PlayerConfig
    current_color: Color
    waiting_for_human: bool
    game_over: bool
    state: GameState
    events: list[MatchEvent] = Field(default_factory=list)


class MatchCreated(BaseModel):
    match_id: str
    game_id: str
    state: MatchState


class HumanMoveResult(BaseModel):
    move_result: MoveResult
    state: MatchState


class AdvanceMatchResult(BaseModel):
    advanced_plies: int
    state: MatchState
