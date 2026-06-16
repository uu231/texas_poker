import json

from dawnwar.cards import Card
from dawnwar.observation import make_observation
from dawnwar.rules import Phase
from dawnwar.state import GameState, TradeRecord


def test_observation_contains_own_hand_but_not_hidden_state():
    state = GameState(
        phase=Phase.TRADING,
        deck=[Card.from_str("2S"), Card.from_str("3S")],
        hands={
            "SB": [Card.from_str("AS"), Card.from_str("KH")],
            "BB": [Card.from_str("QC"), Card.from_str("JD")],
            "UTG": [],
            "D": [],
        },
        discarded_cards={"BB": [Card.from_str("9C")]},
        revealed_cards={"BB": [Card.from_str("QC")]},
    )

    obs = make_observation(state, "SB")
    payload = json.dumps(obs.to_public_dict(), sort_keys=True)

    assert "AS" in payload
    assert "KH" in payload
    assert "QC" in payload
    assert "JD" not in payload
    assert "2S" not in payload
    assert "3S" not in payload
    assert "9C" not in payload


def test_observation_only_includes_selected_players_private_trade_logs():
    state = GameState(
        phase=Phase.TRADING,
        private_trade_logs={
            "SB": [TradeRecord(actor="SB", target="BB", cards_given=["AS"], cards_received=["KC"])],
            "BB": [TradeRecord(actor="BB", target="UTG", cards_given=["QC"], cards_received=["2D"])],
        },
    )

    obs = make_observation(state, "SB")
    payload = json.dumps(obs.to_public_dict(), sort_keys=True)

    assert "AS" in payload
    assert "KC" in payload
    assert "QC" not in payload
    assert "2D" not in payload
