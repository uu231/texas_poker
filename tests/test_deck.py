from dawnwar.cards import create_deck


def test_deck_has_52_unique_cards_and_deal_shape():
    deck = create_deck()
    assert len(deck) == 52
    assert len(set(deck)) == 52
    hands = [deck[i * 10 : (i + 1) * 10] for i in range(4)]
    remaining = deck[40:]
    assert all(len(hand) == 10 for hand in hands)
    assert len(remaining) == 12
