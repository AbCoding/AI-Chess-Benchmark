from __future__ import annotations

from time import perf_counter

from ai_chess_benchmark.context.builders import ContextBuilder, ContextMode
from ai_chess_benchmark.game.service import GameService, InvalidMoveError
from ai_chess_benchmark.harness.models import (
    HarnessAttempt,
    HarnessPrompt,
    HarnessRunResult,
    ToolUsageInfo,
    TranscriptEvent,
)
from ai_chess_benchmark.harness.providers import LlmProvider


class LlmHarness:
    def __init__(self, game_service: GameService, context_builder: ContextBuilder | None = None) -> None:
        self._game_service = game_service
        self._context_builder = context_builder or ContextBuilder()

    def run_turn(
        self,
        *,
        game_id: str,
        provider: LlmProvider,
        system_prompt: str,
        context_mode: ContextMode = "combined",
        scratchpad_enabled: bool = False,
        max_illegal_retries: int = 2,
    ) -> HarnessRunResult:
        attempts: list[HarnessAttempt] = []
        transcript: list[TranscriptEvent] = []
        feedback: list[str] = []

        for attempt_index in range(max_illegal_retries + 1):
            state = self._game_service.get_state(game_id)
            context = self._context_builder.build(state, context_mode)
            prompt = HarnessPrompt(
                system_prompt=system_prompt,
                context=context.content,
                tool_usage=ToolUsageInfo(),
                scratchpad_enabled=scratchpad_enabled,
                feedback=feedback,
            )
            transcript.append(
                TranscriptEvent(
                    event_type="prompt",
                    payload={
                        "attempt_index": attempt_index,
                        "ply": state.ply,
                        "context_mode": context_mode,
                        "prompt": prompt.model_dump(),
                    },
                )
            )

            started_at = perf_counter()
            model_move = provider.propose_move(prompt, state.legal_moves)
            latency_ms = int((perf_counter() - started_at) * 1000)
            transcript.append(
                TranscriptEvent(
                    event_type="model_output",
                    payload={
                        "attempt_index": attempt_index,
                        "move": model_move.move,
                        "raw_output": model_move.raw_output,
                        "latency_ms": latency_ms,
                    },
                )
            )

            try:
                result = self._game_service.submit_move(game_id, model_move.move)
            except InvalidMoveError as exc:
                message = str(exc)
                attempts.append(
                    HarnessAttempt(
                        attempt_index=attempt_index,
                        move=model_move.move,
                        success=False,
                        error_code="illegal_move",
                        error_message=message,
                    )
                )
                transcript.append(
                    TranscriptEvent(
                        event_type="tool_result",
                        payload={
                            "attempt_index": attempt_index,
                            "success": False,
                            "error_code": "illegal_move",
                            "error_message": message,
                        },
                    )
                )
                feedback.append(f"Illegal move: {model_move.move}. {message}")
                continue

            attempts.append(
                HarnessAttempt(
                    attempt_index=attempt_index,
                    move=result.move,
                    success=True,
                )
            )
            transcript.append(
                TranscriptEvent(
                    event_type="tool_result",
                    payload={
                        "attempt_index": attempt_index,
                        "success": True,
                        "move": result.move,
                        "san": result.san,
                        "ply": result.ply,
                    },
                )
            )
            return HarnessRunResult(
                game_id=game_id,
                final_success=True,
                final_move=result.move,
                attempts=attempts,
                transcript=transcript,
            )

        return HarnessRunResult(
            game_id=game_id,
            final_success=False,
            final_move=None,
            attempts=attempts,
            transcript=transcript,
        )
