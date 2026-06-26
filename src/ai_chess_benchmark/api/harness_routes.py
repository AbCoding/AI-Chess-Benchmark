from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ai_chess_benchmark.api.game_routes import game_service
from ai_chess_benchmark.game.service import GameNotFoundError
from ai_chess_benchmark.harness.models import HarnessRunRequest, HarnessRunResult
from ai_chess_benchmark.harness.providers import FakeLlmProvider
from ai_chess_benchmark.harness.service import LlmHarness

router = APIRouter(prefix="/harness", tags=["harness"])
harness = LlmHarness(game_service)


@router.post("/turn", response_model=HarnessRunResult)
def run_harness_turn(request: HarnessRunRequest) -> HarnessRunResult:
    provider = FakeLlmProvider(scripted_moves=request.scripted_moves)
    try:
        return harness.run_turn(
            game_id=request.game_id,
            provider=provider,
            system_prompt=request.system_prompt,
            context_mode=request.context_mode,
            scratchpad_enabled=request.scratchpad_enabled,
            max_illegal_retries=request.max_illegal_retries,
        )
    except GameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
