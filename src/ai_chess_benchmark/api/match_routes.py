from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status

from ai_chess_benchmark.agents.registry import default_registry
from ai_chess_benchmark.api.game_routes import game_service
from ai_chess_benchmark.game.service import GameNotFoundError, InvalidMoveError
from ai_chess_benchmark.matches.models import (
    AdvanceMatchResult,
    CreateMatchRequest,
    HumanMoveRequest,
    HumanMoveResult,
    MatchCreated,
    MatchState,
)
from ai_chess_benchmark.matches.service import MatchNotFoundError, MatchService, WrongTurnError

router = APIRouter(prefix="/matches", tags=["matches"])
match_service = MatchService(game_service=game_service, agent_registry=default_registry)


@router.post("", response_model=MatchCreated, status_code=status.HTTP_201_CREATED)
def create_match(request: CreateMatchRequest) -> MatchCreated:
    try:
        return match_service.create_match(request)
    except (InvalidMoveError, KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{match_id}", response_model=MatchState)
def get_match(match_id: str) -> MatchState:
    try:
        return match_service.get_state(match_id)
    except (GameNotFoundError, MatchNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{match_id}/human-move", response_model=HumanMoveResult)
def submit_human_move(match_id: str, request: HumanMoveRequest) -> HumanMoveResult:
    try:
        return match_service.submit_human_move(
            match_id,
            request.move,
            auto_advance=request.auto_advance,
            max_auto_plies=request.max_auto_plies,
        )
    except (GameNotFoundError, MatchNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except WrongTurnError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/{match_id}/advance", response_model=AdvanceMatchResult)
def advance_match(
    match_id: str,
    max_plies: int = Query(default=1, ge=1, le=200),
) -> AdvanceMatchResult:
    try:
        return match_service.advance(match_id, max_plies=max_plies)
    except (GameNotFoundError, MatchNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
