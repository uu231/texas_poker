from __future__ import annotations

from typing import Protocol

from dawnwar.actions import Action
from dawnwar.agents.base import Agent
from dawnwar.agents.heuristic_agent import HeuristicAgent
from dawnwar.state import Observation


class LLMClient(Protocol):
    def choose_action(self, payload: dict) -> Action:
        ...


class LLMAgent(Agent):
    def __init__(self, client: LLMClient | None = None, fallback: Agent | None = None) -> None:
        self.client = client
        self.fallback = fallback or HeuristicAgent()

    def act(self, observation: Observation) -> Action:
        if self.client is None:
            return self.fallback.act(observation)
        try:
            return self.client.choose_action(observation.to_public_dict())
        except Exception:
            return self.fallback.act(observation)
