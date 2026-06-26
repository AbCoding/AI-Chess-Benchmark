from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status

from ai_chess_benchmark.context.builders import (
    ContextBuilder,
    ContextMode,
    GameContext,
)
from ai_chess_benchmark.game.models import (
    CreateGameRequest,
    GameCreated,
    GameState,
    MoveRequest,
    MoveResult,
)
from ai_chess_benchmark.game.service import (
    GameNotFoundError,
    GameService,
    InvalidMoveError,
    InvalidPlyError,
)

router = APIRouter(prefix="/games", tags=["games"])
game_service = GameService()
context_builder = ContextBuilder()


@router.post("", response_model=GameCreated, status_code=status.HTTP_201_CREATED)
def create_game(request: CreateGameRequest | None = None) -> GameCreated:
    try:
        return game_service.create_game(request.initial_fen if request else None)
    except InvalidMoveError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{game_id}/moves", response_model=MoveResult)
def submit_move(game_id: str, request: MoveRequest) -> MoveResult:
    try:
        return game_service.submit_move(game_id, request.move)
    except GameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InvalidMoveError as exc:
        current_ply = _current_ply_or_zero(game_id)
        return MoveResult(
            game_id=game_id,
            success=False,
            ply=current_ply,
            move=request.move,
            error_code="illegal_move",
            error_message=str(exc),
        )


@router.get("/{game_id}/state", response_model=GameState)
def get_game_state(
    game_id: str,
    ply: int | None = Query(default=None, ge=0, description="Optional historical ply index."),
) -> GameState:
    try:
        return game_service.get_state(game_id, ply)
    except GameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InvalidPlyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{game_id}/context", response_model=GameContext)
def get_game_context(
    game_id: str,
    mode: ContextMode = Query(default="combined"),
    ply: int | None = Query(default=None, ge=0, description="Optional historical ply index."),
) -> GameContext:
    try:
        state = game_service.get_state(game_id, ply)
    except GameNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InvalidPlyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return context_builder.build(state, mode)


def _current_ply_or_zero(game_id: str) -> int:
    try:
        return game_service.get_state(game_id).ply
    except GameNotFoundError:
        return 0
