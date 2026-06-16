from __future__ import annotations

import random
from dataclasses import dataclass, field

from dawnwar.actions import Action
from dawnwar.agents.base import Agent
from dawnwar.agents.heuristic_agent import HeuristicAgent
from dawnwar.cards import Card, cards_to_strings, create_deck
from dawnwar.evaluator import HandRank, best_5_of_10
from dawnwar.observation import make_observation
from dawnwar.rules import ANTE, MAX_CONSECUTIVE_PASSES, MAX_TRADING_TURNS, PLAYERS, Phase
from dawnwar.state import (
    ActionLogEntry,
    ConfidentialCardRecord,
    DiscardEffect,
    FoldEffect,
    GameState,
    LockEffect,
    PenaltyEffect,
    RevealEffect,
    TradeEffect,
    TradeRecord,
    ValidationResult,
)
from dawnwar.validator import validate_action


@dataclass
class SimulationResult:
    state: GameState
    board: list[Card]
    showdown: dict[str, HandRank]
    winners: list[str]
    timeline: list[str] = field(default_factory=list)

    def public_summary(self) -> dict:
        return {
            "phase": self.state.phase.value,
            "board": cards_to_strings(self.board),
            "pot": self.state.pot,
            "stacks": dict(self.state.stacks),
            "winners": list(self.winners),
            "showdown": {player: rank.name for player, rank in self.showdown.items()},
            "timeline": list(self.timeline),
        }


class Engine:
    def __init__(self, agents: dict[str, Agent], seed: int | None = None) -> None:
        self.agents = agents
        self.rng = random.Random(seed)
        self.timeline: list[str] = []

    def run(self) -> SimulationResult:
        state = self._setup()
        self._run_trading(state)
        self._run_discard(state)
        self._deal_board(state)
        showdown = self._showdown(state)
        winners = self._settle(state, showdown)
        state.phase = Phase.COMPLETE
        return SimulationResult(state=state, board=list(state.board), showdown=showdown, winners=winners, timeline=list(self.timeline))

    def _setup(self) -> GameState:
        deck = create_deck()
        self.rng.shuffle(deck)
        state = GameState(phase=Phase.TRADING, deck=deck)
        for player in PLAYERS:
            state.stacks[player] -= ANTE
            state.pot += ANTE
            state.hands[player] = [state.deck.pop() for _ in range(10)]
        self._log(state, "setup", "SYSTEM", f"ante collected, pot {state.pot}bb")
        return state

    def _run_trading(self, state: GameState) -> None:
        consecutive_passes = 0
        turn = 0
        while turn < MAX_TRADING_TURNS and consecutive_passes < MAX_CONSECUTIVE_PASSES and set(PLAYERS) != state.locked:
            player = PLAYERS[turn % len(PLAYERS)]
            if player in state.locked:
                turn += 1
                continue
            obs = make_observation(state, player)
            action = self.agents[player].act(obs)
            result = validate_action(state, player, action)
            if not result.ok and not result.effects:
                action = Action.pass_turn("invalid action fallback")
                result = validate_action(state, player, action)
            self._apply_validation(state, player, action, result)
            consecutive_passes = consecutive_passes + 1 if action.action.value == "pass" else 0
            turn += 1
        self._log(state, "trading", "SYSTEM", "trading ended")

    def _run_discard(self, state: GameState) -> None:
        state.phase = Phase.DISCARD
        fallback = HeuristicAgent()
        for player in PLAYERS:
            obs = make_observation(state, player)
            action = self.agents[player].act(obs)
            result = validate_action(state, player, action)
            if not result.ok:
                action = fallback.act(obs)
                result = validate_action(state, player, action)
            self._apply_validation(state, player, action, result)
        self._log(state, "discard", "SYSTEM", "all players discarded")

    def _deal_board(self, state: GameState) -> None:
        state.phase = Phase.SHOWDOWN
        state.board = [state.deck.pop() for _ in range(5)]
        self._log(state, "board", "SYSTEM", f"Board {' '.join(cards_to_strings(state.board))}")

    def _showdown(self, state: GameState) -> dict[str, HandRank]:
        showdown: dict[str, HandRank] = {}
        for player in PLAYERS:
            if player in state.folded:
                continue
            rank = best_5_of_10(state.kept_cards[player] + state.board)
            showdown[player] = rank
            self._log(state, "showdown", player, f"{rank.name} from {' '.join(cards_to_strings(rank.cards))}")
        return showdown

    def _settle(self, state: GameState, showdown: dict[str, HandRank]) -> list[str]:
        if not showdown:
            return []
        best = max(showdown.values())
        winners = [player for player, rank in showdown.items() if rank == best]
        share, remainder = divmod(state.pot, len(winners))
        for index, player in enumerate(winners):
            state.stacks[player] += share + (1 if index < remainder else 0)
        self._log(state, "settlement", "SYSTEM", f"Winner {', '.join(winners)} wins {state.pot}bb")
        state.pot = 0
        return winners

    def _apply_validation(self, state: GameState, player: str, action: Action, result: ValidationResult) -> None:
        for effect in result.effects:
            if isinstance(effect, PenaltyEffect):
                amount = min(effect.amount, state.stacks[effect.player])
                state.stacks[effect.player] -= amount
                state.pot += amount
                self._log(state, state.phase.value, effect.player, f"penalty {amount}bb: {effect.reason}")
            elif isinstance(effect, TradeEffect):
                self._apply_trade(state, effect)
            elif isinstance(effect, RevealEffect):
                state.revealed_cards[effect.player].extend(effect.cards)
                self._log(state, state.phase.value, effect.player, f"reveals {' '.join(cards_to_strings(effect.cards))}")
            elif isinstance(effect, DiscardEffect):
                discards = list(effect.cards)
                state.discarded_cards[effect.player].extend(discards)
                state.kept_cards[effect.player] = [card for card in state.hands[effect.player] if card not in discards]
                state.hands[effect.player] = []
                self._log(state, state.phase.value, effect.player, "discards 5 cards")
            elif isinstance(effect, LockEffect):
                state.locked.add(effect.player)
                self._log(state, state.phase.value, effect.player, "locks hand")
            elif isinstance(effect, FoldEffect):
                state.folded.add(effect.player)
                self._log(state, state.phase.value, effect.player, "folds")
        if not result.effects:
            self._log(state, state.phase.value, player, action.action.value)

    def _apply_trade(self, state: GameState, effect: TradeEffect) -> None:
        for card in effect.offer_cards:
            state.hands[effect.actor].remove(card)
            state.hands[effect.target].append(card)
            state.confidential_cards[effect.target].append(
                ConfidentialCardRecord(owner=effect.target, card=card, source_player=effect.actor)
            )
        for card in effect.target_cards:
            state.hands[effect.target].remove(card)
            state.hands[effect.actor].append(card)
            state.confidential_cards[effect.actor].append(
                ConfidentialCardRecord(owner=effect.actor, card=card, source_player=effect.target)
            )
        actor_record = TradeRecord(
            actor=effect.actor,
            target=effect.target,
            cards_given=cards_to_strings(effect.offer_cards),
            cards_received=cards_to_strings(effect.target_cards),
        )
        target_record = TradeRecord(
            actor=effect.target,
            target=effect.actor,
            cards_given=cards_to_strings(effect.target_cards),
            cards_received=cards_to_strings(effect.offer_cards),
        )
        state.private_trade_logs[effect.actor].append(actor_record)
        state.private_trade_logs[effect.target].append(target_record)
        self._log(state, state.phase.value, effect.actor, f"trades {len(effect.offer_cards)} card(s) with {effect.target}")

    def _log(self, state: GameState, phase: str, player: str, message: str) -> None:
        entry = ActionLogEntry(phase=phase, player=player, action=message, message=message)
        state.action_log.append(entry)
        self.timeline.append(f"[{phase}] {player}: {message}")
