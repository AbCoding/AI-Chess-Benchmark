from __future__ import annotations

import hashlib
import random

import chess

from ai_chess_benchmark.agents.base import AgentMetadata
from ai_chess_benchmark.game.models import GameState


PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0,
}


class SeededRandomAgent:
    metadata = AgentMetadata(
        id="seeded_random",
        name="Seeded Random",
        description="Chooses a pseudo-random legal move from a stable seed.",
        advertised_elo=250,
    )

    def __init__(self, seed: int = 0) -> None:
        self.seed = seed

    def select_move(self, state: GameState) -> str:
        legal_moves = sorted(state.legal_moves)
        if not legal_moves:
            raise ValueError("No legal moves available.")
        digest = hashlib.sha256(f"{self.seed}:{state.game_id}:{state.ply}".encode()).hexdigest()
        rng = random.Random(int(digest[:16], 16))
        return rng.choice(legal_moves)


class MaterialGreedyAgent:
    metadata = AgentMetadata(
        id="material_greedy",
        name="Material Greedy",
        description="Chooses the legal move with the best immediate material score.",
        advertised_elo=600,
    )

    def select_move(self, state: GameState) -> str:
        board = chess.Board(state.fen)
        return _best_material_move(board, depth=1)


class ShallowMinimaxAgent:
    metadata = AgentMetadata(
        id="shallow_minimax",
        name="Shallow Minimax",
        description="Two-ply minimax over a simple material evaluation.",
        advertised_elo=900,
    )

    def select_move(self, state: GameState) -> str:
        board = chess.Board(state.fen)
        return _best_material_move(board, depth=2)


def _best_material_move(board: chess.Board, depth: int) -> str:
    legal_moves = sorted(board.legal_moves, key=lambda move: move.uci())
    if not legal_moves:
        raise ValueError("No legal moves available.")

    side_to_move = board.turn
    best_move = legal_moves[0]
    best_score = float("-inf")

    for move in legal_moves:
        board.push(move)
        score = _minimax(board, depth - 1, side_to_move)
        board.pop()
        if score > best_score:
            best_score = score
            best_move = move

    return best_move.uci()


def _minimax(board: chess.Board, depth: int, maximizing_color: chess.Color) -> int:
    outcome = board.outcome(claim_draw=True)
    if outcome is not None:
        if outcome.winner is None:
            return 0
        return 100_000 if outcome.winner == maximizing_color else -100_000

    if depth <= 0:
        return _material_score(board, maximizing_color)

    scores: list[int] = []
    for move in sorted(board.legal_moves, key=lambda candidate: candidate.uci()):
        board.push(move)
        scores.append(_minimax(board, depth - 1, maximizing_color))
        board.pop()

    if board.turn == maximizing_color:
        return max(scores)
    return min(scores)


def _material_score(board: chess.Board, color: chess.Color) -> int:
    score = 0
    for piece in board.piece_map().values():
        value = PIECE_VALUES[piece.piece_type]
        score += value if piece.color == color else -value
    return score
