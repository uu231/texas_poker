from __future__ import annotations

from dataclasses import dataclass

from dawnwar.rules import RANKS, SUITS

SMALL_RANKS = frozenset({"2", "3", "4", "5"})
MIDDLE_RANKS = frozenset({"6", "7", "8", "9", "T"})
BIG_RANKS = frozenset({"J", "Q", "K", "A"})
NUMBER_RANKS = frozenset({"2", "3", "4", "5", "7", "8", "9", "T"})
FACE_RANKS = frozenset({"J", "Q", "K"})
PRIME_RANKS = frozenset({"2", "3", "5", "7"})
COMPOSITE_RANKS = frozenset({"4", "6", "8", "9", "T"})
EVEN_RANKS = frozenset({"2", "4", "6", "8", "T", "Q"})
ODD_RANKS = frozenset({"3", "5", "7", "9", "J", "K"})
RED_SUITS = frozenset({"H", "D"})
BLACK_SUITS = frozenset({"S", "C"})


@dataclass(frozen=True, order=True)
class Card:
    rank: str
    suit: str

    def __post_init__(self) -> None:
        if self.rank not in RANKS:
            raise ValueError(f"invalid rank: {self.rank}")
        if self.suit not in SUITS:
            raise ValueError(f"invalid suit: {self.suit}")

    @classmethod
    def from_str(cls, value: str) -> "Card":
        compact = value.strip().upper()
        if len(compact) != 2:
            raise ValueError(f"card must be two characters: {value!r}")
        return cls(rank=compact[0], suit=compact[1])

    def __str__(self) -> str:
        return f"{self.rank}{self.suit}"


def create_deck() -> list[Card]:
    return [Card(rank=rank, suit=suit) for suit in SUITS for rank in RANKS]


def cards_from_strings(values: list[str] | tuple[str, ...]) -> list[Card]:
    return [Card.from_str(value) for value in values]


def cards_to_strings(cards: list[Card] | tuple[Card, ...]) -> list[str]:
    return [str(card) for card in cards]


def is_small(card: Card) -> bool:
    return card.rank in SMALL_RANKS


def is_middle(card: Card) -> bool:
    return card.rank in MIDDLE_RANKS


def is_big(card: Card) -> bool:
    return card.rank in BIG_RANKS


def is_min_rank(card: Card) -> bool:
    return card.rank == "2"


def is_max_rank(card: Card) -> bool:
    return card.rank == "A"


def is_number_card(card: Card) -> bool:
    return card.rank in NUMBER_RANKS


def is_face_card(card: Card) -> bool:
    return card.rank in FACE_RANKS


def is_prime_card(card: Card) -> bool:
    return card.rank in PRIME_RANKS


def is_composite_card(card: Card) -> bool:
    return card.rank in COMPOSITE_RANKS


def is_even_card(card: Card) -> bool:
    return card.rank in EVEN_RANKS


def is_odd_card(card: Card) -> bool:
    return card.rank in ODD_RANKS


def is_red(card: Card) -> bool:
    return card.suit in RED_SUITS


def is_black(card: Card) -> bool:
    return card.suit in BLACK_SUITS
