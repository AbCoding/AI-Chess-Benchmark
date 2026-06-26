from __future__ import annotations

from dataclasses import dataclass, field
from uuid import uuid4

from ai_chess_benchmark.agents.registry import AgentRegistry
from ai_chess_benchmark.game.models import Color, MoveResult
from ai_chess_benchmark.game.service import GameService, InvalidMoveError
from ai_chess_benchmark.harness.providers import FakeLlmProvider
from ai_chess_benchmark.harness.service import LlmHarness
from ai_chess_benchmark.matches.models import (
    AdvanceMatchResult,
    CreateMatchRequest,
    HumanMoveResult,
    MatchCreated,
    MatchEvent,
    MatchState,
    PlayerConfig,
)


class MatchError(Exception):
    pass


class MatchNotFoundError(MatchError):
    pass


class WrongTurnError(MatchError):
    pass


@dataclass
class MatchRecord:
    match_id: str
    game_id: str
    white: PlayerConfig
    black: PlayerConfig
    events: list[MatchEvent] = field(default_factory=list)


class MatchService:
    def __init__(self, game_service: GameService, agent_registry: AgentRegistry) -> None:
        self._game_service = game_service
        self._agent_registry = agent_registry
        self._harness = LlmHarness(game_service)
        self._matches: dict[str, MatchRecord] = {}

    def create_match(self, request: CreateMatchRequest) -> MatchCreated:
        self._validate_player(request.white)
        self._validate_player(request.black)
        game = self._game_service.create_game(request.initial_fen)
        match_id = str(uuid4())
        record = MatchRecord(
            match_id=match_id,
            game_id=game.game_id,
            white=request.white,
            black=request.black,
        )
        self._matches[match_id] = record
        return MatchCreated(match_id=match_id, game_id=game.game_id, state=self.get_state(match_id))

    def get_state(self, match_id: str) -> MatchState:
        record = self._get_record(match_id)
        game_state = self._game_service.get_state(record.game_id)
        current_color = game_state.turn
        current_player = self._player_for_color(record, current_color)
        return MatchState(
            match_id=record.match_id,
            game_id=record.game_id,
            white=record.white,
            black=record.black,
            current_player=current_player,
            current_color=current_color,
            waiting_for_human=current_player.kind == "human" and game_state.result == "active",
            game_over=game_state.result != "active",
            state=game_state,
            events=record.events[-20:],
        )

    def submit_human_move(
        self,
        match_id: str,
        move: str,
        *,
        auto_advance: bool = True,
        max_auto_plies: int = 1,
    ) -> HumanMoveResult:
        record = self._get_record(match_id)
        state = self.get_state(match_id)
        if state.game_over:
            raise WrongTurnError("Game is already over.")
        if not state.waiting_for_human:
            raise WrongTurnError("It is not a human player's turn.")

        try:
            move_result = self._game_service.submit_move(record.game_id, move)
        except InvalidMoveError as exc:
            move_result = MoveResult(
                game_id=record.game_id,
                success=False,
                ply=state.state.ply,
                move=move,
                error_code="illegal_move",
                error_message=str(exc),
            )

        record.events.append(
            MatchEvent(
                color=state.current_color,
                player_kind="human",
                player_name=self._player_name(state.current_player, state.current_color),
                move=move,
                success=move_result.success,
                message=move_result.error_message,
            )
        )

        if move_result.success and auto_advance and max_auto_plies > 0:
            self.advance(match_id, max_plies=max_auto_plies)

        return HumanMoveResult(move_result=move_result, state=self.get_state(match_id))

    def advance(self, match_id: str, max_plies: int = 1) -> AdvanceMatchResult:
        record = self._get_record(match_id)
        advanced = 0

        for _ in range(max_plies):
            match_state = self.get_state(match_id)
            if match_state.game_over or match_state.waiting_for_human:
                break

            player = match_state.current_player
            if player.kind == "deterministic_agent":
                move = self._agent_move(player, match_state)
                result = self._game_service.submit_move(record.game_id, move)
                self._append_event(record, match_state.current_color, player, result.move, True, None)
                advanced += 1
                continue

            if player.kind == "llm_agent":
                provider = FakeLlmProvider(scripted_moves=player.scripted_moves)
                result = self._harness.run_turn(
                    game_id=record.game_id,
                    provider=provider,
                    system_prompt=player.system_prompt,
                    context_mode=player.context_mode,
                    scratchpad_enabled=player.scratchpad_enabled,
                    max_illegal_retries=player.max_illegal_retries,
                )
                self._append_event(
                    record,
                    match_state.current_color,
                    player,
                    result.final_move,
                    result.final_success,
                    None if result.final_success else "LLM agent did not produce a legal move.",
                )
                if not result.final_success:
                    break
                advanced += 1
                continue

            break

        return AdvanceMatchResult(advanced_plies=advanced, state=self.get_state(match_id))

    def _get_record(self, match_id: str) -> MatchRecord:
        try:
            return self._matches[match_id]
        except KeyError as exc:
            raise MatchNotFoundError(f"Unknown match id: {match_id}") from exc

    def _player_for_color(self, record: MatchRecord, color: Color) -> PlayerConfig:
        return record.white if color == "white" else record.black

    def _validate_player(self, player: PlayerConfig) -> None:
        if player.kind == "deterministic_agent":
            if not player.agent_id:
                raise ValueError("Deterministic agent players require agent_id.")
            self._agent_registry.get(player.agent_id)

    def _agent_move(self, player: PlayerConfig, match_state: MatchState) -> str:
        if player.agent_id is None:
            raise ValueError("Deterministic agent players require agent_id.")
        return self._agent_registry.select_move(player.agent_id, match_state.state).move

    def _append_event(
        self,
        record: MatchRecord,
        color: Color,
        player: PlayerConfig,
        move: str | None,
        success: bool,
        message: str | None,
    ) -> None:
        record.events.append(
            MatchEvent(
                color=color,
                player_kind=player.kind,
                player_name=self._player_name(player, color),
                move=move,
                success=success,
                message=message,
            )
        )

    def _player_name(self, player: PlayerConfig, color: Color) -> str:
        if player.name:
            return player.name
        if player.kind == "human":
            return f"{color.title()} Human"
        if player.kind == "deterministic_agent":
            return player.agent_id or "Deterministic Agent"
        return "LLM Agent"
