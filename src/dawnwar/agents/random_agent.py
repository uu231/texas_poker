from __future__ import annotations

import random

from dawnwar.actions import Action, ActionType
from dawnwar.agents.base import Agent
from dawnwar.rules import Phase
from dawnwar.state import Observation


class RandomAgent(Agent):
    def __init__(self, seed: int | None = None) -> None:
        self._rng = random.Random(seed)

    def act(self, observation: Observation) -> Action:
        if observation.phase == Phase.DISCARD:
            return Action.discard(self._rng.sample(observation.my_hand, 5), "random discard")
        if observation.phase == Phase.TRADING:
            choices = [action for action in (ActionType.PASS.value, ActionType.LOCK_HAND.value) if action in observation.legal_actions]
            selected = self._rng.choice(choices or [ActionType.PASS.value])
            if selected == ActionType.LOCK_HAND.value:
                return Action.lock_hand("random lock")
            return Action.pass_turn("random pass")
        if observation.phase == Phase.SHOWDOWN:
            return Action.check("random check")
        return Action.pass_turn("no legal action")
