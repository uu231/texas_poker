from dawnwar.actions import Action, ActionType, CardCondition, TradeRequest
from dawnwar.cards import Card
from dawnwar.rules import Phase
from dawnwar.state import ConfidentialCardRecord, GameState, PenaltyEffect, TradeEffect
from dawnwar.validator import validate_action


def trade_action(**kwargs):
    defaults = {
        "action": ActionType.PROPOSE_TRADE,
        "target": "BB",
        "offer_cards": (Card.from_str("7H"),),
        "offer_condition": CardCondition(color="red", rank_class="middle"),
        "request": TradeRequest(count=1, condition=CardCondition(color="black", rank_class="big")),
        "public_message": "red middle for black big",
    }
    defaults.update(kwargs)
    return Action(**defaults)


def test_cannot_trade_card_actor_does_not_own():
    state = GameState(phase=Phase.TRADING, hands={"SB": [], "BB": [Card.from_str("KC")], "UTG": [], "D": []})

    result = validate_action(state, "SB", trade_action())

    assert not result.ok
    assert "does not own" in result.error


def test_cannot_make_unequal_trade_request():
    state = GameState(
        phase=Phase.TRADING,
        hands={"SB": [Card.from_str("7H")], "BB": [Card.from_str("KC")], "UTG": [], "D": []},
    )
    action = trade_action(request=TradeRequest(count=2, condition=CardCondition(color="black")))

    result = validate_action(state, "SB", action)

    assert not result.ok
    assert "equal" in result.error


def test_false_formal_trade_description_produces_penalty_without_mutating_state():
    state = GameState(
        phase=Phase.TRADING,
        hands={"SB": [Card.from_str("7H")], "BB": [Card.from_str("KC")], "UTG": [], "D": []},
        stacks={"SB": 100, "BB": 100, "UTG": 100, "D": 100},
    )
    action = trade_action(offer_condition=CardCondition(color="black"))

    result = validate_action(state, "SB", action)

    assert not result.ok
    assert isinstance(result.effects[0], PenaltyEffect)
    assert result.effects[0].amount == 10
    assert state.stacks["SB"] == 100
    assert state.hands["SB"] == [Card.from_str("7H")]


def test_valid_trade_returns_trade_effect_without_mutating_state():
    state = GameState(
        phase=Phase.TRADING,
        hands={"SB": [Card.from_str("7H")], "BB": [Card.from_str("KC")], "UTG": [], "D": []},
    )

    result = validate_action(state, "SB", trade_action())

    assert result.ok
    assert isinstance(result.effects[0], TradeEffect)
    assert result.effects[0].offer_cards == (Card.from_str("7H"),)
    assert result.effects[0].target_cards == (Card.from_str("KC"),)
    assert state.hands["SB"] == [Card.from_str("7H")]
    assert state.hands["BB"] == [Card.from_str("KC")]


def test_confidential_cards_cannot_be_revealed():
    card = Card.from_str("KC")
    state = GameState(
        phase=Phase.TRADING,
        hands={"SB": [card], "BB": [], "UTG": [], "D": []},
        confidential_cards={"SB": [ConfidentialCardRecord(owner="SB", card=card, source_player="BB")]},
    )
    action = Action.reveal_cards([card], "revealing traded card")

    result = validate_action(state, "SB", action)

    assert not result.ok
    assert "confidential" in result.error
