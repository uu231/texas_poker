from __future__ import annotations

from dawnwar.agents.base import Agent
from dawnwar.agents.heuristic_agent import HeuristicAgent
from dawnwar.agents.random_agent import RandomAgent
from dawnwar.engine import Engine, SimulationResult
from dawnwar.rules import PLAYERS


def build_agents(agent_kind: str = "heuristic", seed: int | None = None) -> dict[str, Agent]:
    if agent_kind == "random":
        return {player: RandomAgent(None if seed is None else seed + index) for index, player in enumerate(PLAYERS)}
    if agent_kind == "heuristic":
        return {player: HeuristicAgent() for player in PLAYERS}
    raise ValueError(f"unknown agent kind: {agent_kind}")


def run_game(seed: int | None = None, agent_kind: str = "heuristic") -> SimulationResult:
    agents = build_agents(agent_kind=agent_kind, seed=seed)
    return Engine(agents=agents, seed=seed).run()
