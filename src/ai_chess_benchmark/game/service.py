from __future__ import annotations

from dataclasses import dataclass, field
from uuid import uuid4

import chess

from ai_chess_benchmark.game.models import (
    GameCreated,
    GameResult,
    GameState,
    MoveResult,
    PieceInfo,
)


class GameError(Exception):
    """Base exception for game service failures."""


class GameNotFoundError(GameError):
    pass


class InvalidMoveError(GameError):
    pass


class InvalidPlyError(GameError):
    pass


@dataclass
class GameRecord:
    game_id: str
    initial_fen: str = chess.STARTING_FEN
    move_history_uci: list[str] = field(default_factory=list)


class GameService:
    def __init__(self) -> None:
        self._games: dict[str, GameRecord] = {}

    def create_game(self, initial_fen: str | None = None) -> GameCreated:
        fen = initial_fen or chess.STARTING_FEN
        self._validate_fen(fen)
        game_id = str(uuid4())
        self._games[game_id] = GameRecord(game_id=game_id, initial_fen=fen)
        return GameCreated(game_id=game_id, state=self.get_state(game_id))

    def submit_move(self, game_id: str, move_uci: str) -> MoveResult:
        record = self._get_record(game_id)
        board = self._board_at(record, len(record.move_history_uci))
        normalized_move = move_uci.strip().lower()

        try:
            move = chess.Move.from_uci(normalized_move)
        except ValueError as exc:
            raise InvalidMoveError(f"Move must be valid UCI notation: {move_uci}") from exc

        if move not in board.legal_moves:
            raise InvalidMoveError(f"Illegal move for current position: {move_uci}")

        san = board.san(move)
        board.push(move)
        record.move_history_uci.append(normalized_move)
        return MoveResult(
            game_id=game_id,
            success=True,
            ply=len(record.move_history_uci),
            move=normalized_move,
            san=san,
        )

    def get_state(self, game_id: str, ply: int | None = None) -> GameState:
        record = self._get_record(game_id)
        target_ply = len(record.move_history_uci) if ply is None else ply
        board = self._board_at(record, target_ply)
        move_history_san = self._san_history(record, target_ply)
        move_history_uci = record.move_history_uci[:target_ply]

        return GameState(
            game_id=game_id,
            ply=target_ply,
            fen=board.fen(),
            turn="white" if board.turn == chess.WHITE else "black",
            legal_moves=sorted(move.uci() for move in board.legal_moves),
            move_history_uci=move_history_uci,
            move_history_san=move_history_san,
            pieces=self._pieces(board),
            is_check=board.is_check(),
            is_checkmate=board.is_checkmate(),
            is_stalemate=board.is_stalemate(),
            result=self._result(board),
            winner=self._winner(board),
        )

    def _get_record(self, game_id: str) -> GameRecord:
        try:
            return self._games[game_id]
        except KeyError as exc:
            raise GameNotFoundError(f"Unknown game id: {game_id}") from exc

    def _board_at(self, record: GameRecord, ply: int) -> chess.Board:
        if ply < 0 or ply > len(record.move_history_uci):
            raise InvalidPlyError(
                f"Ply must be between 0 and {len(record.move_history_uci)}, got {ply}"
            )

        board = chess.Board(record.initial_fen)
        for move_uci in record.move_history_uci[:ply]:
            board.push(chess.Move.from_uci(move_uci))
        return board

    def _san_history(self, record: GameRecord, ply: int) -> list[str]:
        board = chess.Board(record.initial_fen)
        san_moves: list[str] = []
        for move_uci in record.move_history_uci[:ply]:
            move = chess.Move.from_uci(move_uci)
            san_moves.append(board.san(move))
            board.push(move)
        return san_moves

    def _pieces(self, board: chess.Board) -> list[PieceInfo]:
        pieces: list[PieceInfo] = []
        for square, piece in sorted(board.piece_map().items()):
            pieces.append(
                PieceInfo(
                    square=chess.square_name(square),
                    piece=piece.symbol().upper(),
                    color="white" if piece.color == chess.WHITE else "black",
                )
            )
        return pieces

    def _result(self, board: chess.Board) -> GameResult:
        outcome = board.outcome(claim_draw=True)
        if outcome is None:
            return "active"
        return outcome.termination.name.lower()

    def _winner(self, board: chess.Board) -> str | None:
        outcome = board.outcome(claim_draw=True)
        if outcome is None or outcome.winner is None:
            return None
        return "white" if outcome.winner == chess.WHITE else "black"

    def _validate_fen(self, fen: str) -> None:
        try:
            chess.Board(fen)
        except ValueError as exc:
            raise InvalidMoveError(f"Invalid initial FEN: {fen}") from exc
