from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from itertools import combinations

from dawnwar.cards import Card
from dawnwar.rules import RANK_VALUE

CATEGORY_NAMES = {
    9: "royal_flush",
    8: "straight_flush",
    7: "four_of_a_kind",
    6: "full_house",
    5: "flush",
    4: "straight",
    3: "three_of_a_kind",
    2: "two_pair",
    1: "one_pair",
    0: "high_card",
}


@dataclass(frozen=True)
class HandRank:
    category: int
    tiebreakers: tuple[int, ...]
    name: str
    cards: tuple[Card, ...]

    def _key(self) -> tuple[int, tuple[int, ...]]:
        return self.category, self.tiebreakers

    def __lt__(self, other: "HandRank") -> bool:
        return self._key() < other._key()

    def __le__(self, other: "HandRank") -> bool:
        return self._key() <= other._key()

    def __gt__(self, other: "HandRank") -> bool:
        return self._key() > other._key()

    def __ge__(self, other: "HandRank") -> bool:
        return self._key() >= other._key()


def _rank_values(cards: tuple[Card, ...]) -> list[int]:
    return sorted((RANK_VALUE[card.rank] for card in cards), reverse=True)


def _straight_high(values: list[int]) -> int | None:
    unique = sorted(set(values), reverse=True)
    if set(unique) == {14, 5, 4, 3, 2}:
        return 5
    if len(unique) != 5:
        return None
    if unique[0] - unique[-1] == 4:
        return unique[0]
    return None


def _ordered_cards(cards: tuple[Card, ...], values: tuple[int, ...]) -> tuple[Card, ...]:
    remaining = list(cards)
    ordered: list[Card] = []
    for value in values:
        for card in remaining:
            if RANK_VALUE[card.rank] == value:
                ordered.append(card)
                remaining.remove(card)
                break
    return tuple(ordered)


def evaluate_5_cards(cards: list[Card] | tuple[Card, ...]) -> HandRank:
    hand = tuple(cards)
    if len(hand) != 5:
        raise ValueError("evaluate_5_cards requires exactly 5 cards")

    values = _rank_values(hand)
    counts = Counter(values)
    by_count = sorted(counts.items(), key=lambda item: (item[1], item[0]), reverse=True)
    is_flush = len({card.suit for card in hand}) == 1
    straight_high = _straight_high(values)

    if is_flush and straight_high == 14:
        ordered = _ordered_cards(hand, (14, 13, 12, 11, 10))
        return HandRank(9, (14,), CATEGORY_NAMES[9], ordered)
    if is_flush and straight_high is not None:
        return HandRank(8, (straight_high,), CATEGORY_NAMES[8], tuple(sorted(hand, key=lambda card: RANK_VALUE[card.rank], reverse=True)))
    if by_count[0][1] == 4:
        quad = by_count[0][0]
        kicker = max(value for value in values if value != quad)
        return HandRank(7, (quad, kicker), CATEGORY_NAMES[7], tuple(sorted(hand, key=lambda card: (RANK_VALUE[card.rank] == quad, RANK_VALUE[card.rank]), reverse=True)))
    if by_count[0][1] == 3 and by_count[1][1] == 2:
        return HandRank(6, (by_count[0][0], by_count[1][0]), CATEGORY_NAMES[6], tuple(sorted(hand, key=lambda card: (counts[RANK_VALUE[card.rank]], RANK_VALUE[card.rank]), reverse=True)))
    if is_flush:
        return HandRank(5, tuple(values), CATEGORY_NAMES[5], tuple(sorted(hand, key=lambda card: RANK_VALUE[card.rank], reverse=True)))
    if straight_high is not None:
        return HandRank(4, (straight_high,), CATEGORY_NAMES[4], tuple(sorted(hand, key=lambda card: RANK_VALUE[card.rank], reverse=True)))
    if by_count[0][1] == 3:
        trip = by_count[0][0]
        kickers = tuple(sorted((value for value in values if value != trip), reverse=True))
        return HandRank(3, (trip, *kickers), CATEGORY_NAMES[3], tuple(sorted(hand, key=lambda card: (counts[RANK_VALUE[card.rank]], RANK_VALUE[card.rank]), reverse=True)))
    pairs = sorted((value for value, count in counts.items() if count == 2), reverse=True)
    if len(pairs) == 2:
        kicker = max(value for value in values if value not in pairs)
        return HandRank(2, (*pairs, kicker), CATEGORY_NAMES[2], tuple(sorted(hand, key=lambda card: (counts[RANK_VALUE[card.rank]], RANK_VALUE[card.rank]), reverse=True)))
    if len(pairs) == 1:
        pair = pairs[0]
        kickers = tuple(sorted((value for value in values if value != pair), reverse=True))
        return HandRank(1, (pair, *kickers), CATEGORY_NAMES[1], tuple(sorted(hand, key=lambda card: (counts[RANK_VALUE[card.rank]], RANK_VALUE[card.rank]), reverse=True)))
    return HandRank(0, tuple(values), CATEGORY_NAMES[0], tuple(sorted(hand, key=lambda card: RANK_VALUE[card.rank], reverse=True)))


def best_5_of_10(cards: list[Card] | tuple[Card, ...]) -> HandRank:
    if len(cards) != 10:
        raise ValueError("best_5_of_10 requires exactly 10 cards")
    best: HandRank | None = None
    for combo in combinations(cards, 5):
        rank = evaluate_5_cards(combo)
        if best is None or rank > best:
            best = rank
    if best is None:
        raise ValueError("no 5-card combinations available")
    return best
