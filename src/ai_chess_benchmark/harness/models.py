from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from ai_chess_benchmark.context.builders import ContextMode


class HarnessRunRequest(BaseModel):
    game_id: str
    system_prompt: str = "You are a chess-playing AI. Choose one legal move in UCI notation."
    context_mode: ContextMode = "combined"
    scratchpad_enabled: bool = False
    max_illegal_retries: int = Field(default=2, ge=0, le=10)
    scripted_moves: list[str] = Field(
        default_factory=list,
        description="Fake provider moves for deterministic local harness tests.",
    )


class ToolUsageInfo(BaseModel):
    name: str = "submit_move"
    description: str = "Submit a chess move in UCI notation."
    input_schema: dict[str, Any] = Field(
        default_factory=lambda: {
            "type": "object",
            "properties": {"move": {"type": "string"}},
            "required": ["move"],
        }
    )


class HarnessPrompt(BaseModel):
    system_prompt: str
    context: dict[str, Any]
    tool_usage: ToolUsageInfo
    scratchpad_enabled: bool
    feedback: list[str]


class ModelMove(BaseModel):
    move: str
    raw_output: dict[str, Any] = Field(default_factory=dict)


class HarnessAttempt(BaseModel):
    attempt_index: int
    move: str
    success: bool
    error_code: str | None = None
    error_message: str | None = None


class TranscriptEvent(BaseModel):
    event_type: str
    payload: dict[str, Any]


class HarnessRunResult(BaseModel):
    game_id: str
    final_success: bool
    final_move: str | None
    attempts: list[HarnessAttempt]
    transcript: list[TranscriptEvent]
