from dawnwar.cards import Card
from dawnwar.evaluator import best_5_of_10, evaluate_5_cards


def cards(value: str) -> list[Card]:
    return [Card.from_str(token) for token in value.split()]


def test_standard_hand_ordering():
    royal_flush = evaluate_5_cards(cards("AS KS QS JS TS"))
    straight_flush = evaluate_5_cards(cards("9S 8S 7S 6S 5S"))
    four_kind = evaluate_5_cards(cards("AS AH AD AC 2S"))
    full_house = evaluate_5_cards(cards("KS KH KD 2C 2D"))
    flush = evaluate_5_cards(cards("AS JS 9S 5S 2S"))
    straight = evaluate_5_cards(cards("9S 8H 7D 6C 5S"))
    trips = evaluate_5_cards(cards("QS QH QD 8C 2S"))
    two_pair = evaluate_5_cards(cards("JS JH 4D 4C AS"))
    one_pair = evaluate_5_cards(cards("TS TH 8D 5C 2S"))
    high_card = evaluate_5_cards(cards("AS JH 8D 5C 2S"))

    assert royal_flush > straight_flush
    assert straight_flush > four_kind
    assert four_kind > full_house
    assert full_house > flush
    assert flush > straight
    assert straight > trips
    assert trips > two_pair
    assert two_pair > one_pair
    assert one_pair > high_card


def test_wheel_straight_is_supported():
    wheel = evaluate_5_cards(cards("AS 2H 3D 4C 5S"))
    high_card = evaluate_5_cards(cards("AS KH 9D 4C 2S"))
    assert wheel > high_card
    assert wheel.name == "straight"


def test_best_5_of_10_chooses_royal_flush():
    hand = best_5_of_10(cards("AS KS QS JS TS 2C 3D 4H 8C 9D"))
    assert hand.name == "royal_flush"
    assert [str(card) for card in hand.cards] == ["AS", "KS", "QS", "JS", "TS"]
