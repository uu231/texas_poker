from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from dawnwar.cards import Card


class ActionType(StrEnum):
    PASS = "pass"
    LOCK_HAND = "lock_hand"
    REVEAL_CARDS = "reveal_cards"
    PROPOSE_TRADE = "propose_trade"
    DISCARD = "discard"
    CHECK = "check"
    FOLD = "fold"


@dataclass(frozen=True)
class CardCondition:
    color: str | None = None
    rank_class: str | None = None
    suit: str | None = None
    rank: str | None = None


@dataclass(frozen=True)
class TradeRequest:
    count: int
    condition: CardCondition = field(default_factory=CardCondition)


@dataclass(frozen=True)
class Action:
    action: ActionType
    target: str | None = None
    cards: tuple[Card, ...] = ()
    offer_cards: tuple[Card, ...] = ()
    offer_condition: CardCondition | None = None
    request: TradeRequest | None = None
    public_message: str = ""
    reason: str = ""

    @classmethod
    def pass_turn(cls, reason: str = "") -> "Action":
        return cls(action=ActionType.PASS, reason=reason)

    @classmethod
    def lock_hand(cls, reason: str = "") -> "Action":
        return cls(action=ActionType.LOCK_HAND, reason=reason)

    @classmethod
    def reveal_cards(cls, cards: list[Card], public_message: str = "") -> "Action":
        return cls(action=ActionType.REVEAL_CARDS, cards=tuple(cards), public_message=public_message)

    @classmethod
    def discard(cls, cards: list[Card], reason: str = "") -> "Action":
        return cls(action=ActionType.DISCARD, cards=tuple(cards), reason=reason)

    @classmethod
    def check(cls, reason: str = "") -> "Action":
        return cls(action=ActionType.CHECK, reason=reason)

    @classmethod
    def fold(cls, reason: str = "") -> "Action":
        return cls(action=ActionType.FOLD, reason=reason)
