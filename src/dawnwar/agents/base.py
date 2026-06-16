from __future__ import annotations

from abc import ABC, abstractmethod

from dawnwar.actions import Action
from dawnwar.state import Observation


class Agent(ABC):
    @abstractmethod
    def act(self, observation: Observation) -> Action:
        raise NotImplementedError
