from dawnwar.actions import Action, ActionType
from dawnwar.agents.heuristic_agent import HeuristicAgent
from dawnwar.agents.llm_agent import LLMAgent
from dawnwar.agents.random_agent import RandomAgent
from dawnwar.cards import Card
from dawnwar.rules import Phase
from dawnwar.state import Observation


def observation(phase: Phase) -> Observation:
    hand = [Card.from_str(value) for value in ["AS", "KS", "QS", "JS", "TS", "9C", "8D", "7H", "6S", "5C"]]
    return Observation(
        player="SB",
        phase=phase,
        my_hand=hand,
        my_kept_cards=None,
        board=[],
        pot=40,
        stacks={"SB": 90, "BB": 90, "UTG": 90, "D": 90},
        folded=set(),
        locked=set(),
        revealed_cards={},
        public_claims=[],
        my_private_trade_log=[],
        legal_actions=[ActionType.PASS.value, ActionType.LOCK_HAND.value],
    )


def test_random_agent_returns_structured_trading_action():
    action = RandomAgent(seed=1).act(observation(Phase.TRADING))

    assert isinstance(action, Action)
    assert action.action in {ActionType.PASS, ActionType.LOCK_HAND}


def test_heuristic_agent_discards_exactly_five_cards():
    obs = observation(Phase.DISCARD)
    action = HeuristicAgent().act(obs)

    assert action.action == ActionType.DISCARD
    assert len(action.cards) == 5
    assert all(card in obs.my_hand for card in action.cards)


def test_llm_agent_without_client_falls_back_to_heuristic():
    obs = observation(Phase.DISCARD)
    action = LLMAgent(client=None).act(obs)

    assert action.action == ActionType.DISCARD
    assert len(action.cards) == 5
