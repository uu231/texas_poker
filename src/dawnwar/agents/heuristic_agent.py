from __future__ import annotations

from itertools import combinations

from dawnwar.actions import Action
from dawnwar.agents.base import Agent
from dawnwar.evaluator import evaluate_5_cards
from dawnwar.rules import Phase
from dawnwar.state import Observation


class HeuristicAgent(Agent):
    def act(self, observation: Observation) -> Action:
        if observation.phase == Phase.DISCARD:
            return Action.discard(self._choose_discards(observation.my_hand), "keep strongest current 5-card hand")
        if observation.phase == Phase.TRADING:
            if self._is_lock_worthy(observation):
                return Action.lock_hand("hand is strong enough")
            return Action.pass_turn("no profitable structured trade")
        if observation.phase == Phase.SHOWDOWN:
            return Action.check("continue to showdown")
        return Action.pass_turn("no legal action")

    def _choose_discards(self, hand: list) -> list:
        if len(hand) < 5:
            return []
        best_keep = max(combinations(hand, 5), key=evaluate_5_cards)
        keep_set = set(best_keep)
        return [card for card in hand if card not in keep_set]

    def _is_lock_worthy(self, observation: Observation) -> bool:
        if len(observation.my_hand) < 5:
            return False
        best = max((evaluate_5_cards(combo) for combo in combinations(observation.my_hand, 5)))
        return best.category >= 2
