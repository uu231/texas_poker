from dawnwar.cards import (
    Card,
    is_black,
    is_big,
    is_composite_card,
    is_even_card,
    is_face_card,
    is_middle,
    is_number_card,
    is_odd_card,
    is_prime_card,
    is_red,
    is_small,
)


def test_special_card_classification_rules():
    assert not is_odd_card(Card.from_str("AS"))
    assert not is_even_card(Card.from_str("AS"))
    assert is_even_card(Card.from_str("QH"))
    assert is_even_card(Card.from_str("TD"))
    assert is_composite_card(Card.from_str("TD"))
    assert is_composite_card(Card.from_str("6C"))
    assert not is_number_card(Card.from_str("6C"))
    assert is_face_card(Card.from_str("JS"))
    assert is_face_card(Card.from_str("QH"))
    assert is_face_card(Card.from_str("KD"))
    assert is_prime_card(Card.from_str("7S"))


def test_rank_classification_boundaries():
    assert is_small(Card.from_str("2S"))
    assert is_small(Card.from_str("5H"))
    assert is_middle(Card.from_str("6D"))
    assert is_middle(Card.from_str("TC"))
    assert is_big(Card.from_str("JS"))
    assert is_big(Card.from_str("AH"))


def test_color_classification():
    assert is_red(Card.from_str("AH"))
    assert is_red(Card.from_str("2D"))
    assert is_black(Card.from_str("KS"))
    assert is_black(Card.from_str("3C"))


def test_card_parse_and_string_round_trip():
    card = Card.from_str("AS")
    assert card.rank == "A"
    assert card.suit == "S"
    assert str(card) == "AS"
