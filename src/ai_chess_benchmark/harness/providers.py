from __future__ import annotations

from typing import Protocol

from ai_chess_benchmark.harness.models import HarnessPrompt, ModelMove


class LlmProvider(Protocol):
    def propose_move(self, prompt: HarnessPrompt, legal_moves: list[str]) -> ModelMove:
        """Return the model's attempted chess move."""


class FakeLlmProvider:
    """Deterministic provider used for local development and tests."""

    def __init__(self, scripted_moves: list[str] | None = None) -> None:
        self._scripted_moves = scripted_moves or []
        self._index = 0

    def propose_move(self, prompt: HarnessPrompt, legal_moves: list[str]) -> ModelMove:
        if self._index < len(self._scripted_moves):
            move = self._scripted_moves[self._index]
            self._index += 1
        elif legal_moves:
            move = sorted(legal_moves)[0]
        else:
            move = ""

        return ModelMove(
            move=move,
            raw_output={
                "provider": "fake",
                "scratchpad_enabled": prompt.scratchpad_enabled,
                "feedback_count": len(prompt.feedback),
            },
        )
