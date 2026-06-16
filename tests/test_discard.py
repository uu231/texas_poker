from dawnwar.actions import Action
from dawnwar.cards import Card
from dawnwar.rules import Phase
from dawnwar.state import DiscardEffect, GameState
from dawnwar.validator import validate_action


def test_discard_must_contain_exactly_five_cards():
    state = GameState(
        phase=Phase.DISCARD,
        hands={"SB": [Card.from_str(value) for value in ["AS", "KS", "QS", "JS", "TS", "9S"]]},
    )

    result = validate_action(state, "SB", Action.discard([Card.from_str("AS")]))

    assert not result.ok
    assert "exactly 5" in result.error


def test_discard_cannot_include_unowned_cards():
    state = GameState(
        phase=Phase.DISCARD,
        hands={"SB": [Card.from_str(value) for value in ["AS", "KS", "QS", "JS", "TS"]]},
    )
    action = Action.discard([Card.from_str(value) for value in ["AS", "KS", "QS", "JS", "2C"]])

    result = validate_action(state, "SB", action)

    assert not result.ok
    assert "does not own" in result.error


def test_valid_discard_returns_effect_without_mutating_state():
    hand = [Card.from_str(value) for value in ["AS", "KS", "QS", "JS", "TS", "9S", "8S", "7S", "6S", "5S"]]
    state = GameState(phase=Phase.DISCARD, hands={"SB": list(hand)})
    discards = hand[:5]

    result = validate_action(state, "SB", Action.discard(discards))

    assert result.ok
    assert isinstance(result.effects[0], DiscardEffect)
    assert result.effects[0].cards == tuple(discards)
    assert state.hands["SB"] == hand
