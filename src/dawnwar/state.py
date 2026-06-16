from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from dawnwar.cards import Card, cards_to_strings
from dawnwar.rules import PLAYERS, STARTING_STACK, Phase


def _player_card_map() -> dict[str, list[Card]]:
    return {player: [] for player in PLAYERS}


def _player_int_map(value: int = 0) -> dict[str, int]:
    return {player: value for player in PLAYERS}


@dataclass(frozen=True)
class PublicClaim:
    player: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return {"player": self.player, "message": self.message}


@dataclass(frozen=True)
class TradeRecord:
    actor: str
    target: str
    cards_given: list[str]
    cards_received: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "actor": self.actor,
            "target": self.target,
            "cards_given": list(self.cards_given),
            "cards_received": list(self.cards_received),
        }


@dataclass(frozen=True)
class ConfidentialCardRecord:
    owner: str
    card: Card
    source_player: str


@dataclass(frozen=True)
class ActionLogEntry:
    phase: str
    player: str
    action: str
    message: str = ""

    def to_dict(self) -> dict[str, str]:
        return {
            "phase": self.phase,
            "player": self.player,
            "action": self.action,
            "message": self.message,
        }


@dataclass(frozen=True)
class PenaltyEffect:
    player: str
    amount: int
    reason: str


@dataclass(frozen=True)
class TradeEffect:
    actor: str
    target: str
    offer_cards: tuple[Card, ...]
    target_cards: tuple[Card, ...]


@dataclass(frozen=True)
class RevealEffect:
    player: str
    cards: tuple[Card, ...]


@dataclass(frozen=True)
class DiscardEffect:
    player: str
    cards: tuple[Card, ...]


@dataclass(frozen=True)
class LockEffect:
    player: str


@dataclass(frozen=True)
class FoldEffect:
    player: str


Effect = PenaltyEffect | TradeEffect | RevealEffect | DiscardEffect | LockEffect | FoldEffect


@dataclass(frozen=True)
class ValidationResult:
    ok: bool
    error: str = ""
    effects: tuple[Effect, ...] = ()
    events: tuple[ActionLogEntry, ...] = ()

    @classmethod
    def valid(cls, *effects: Effect, events: tuple[ActionLogEntry, ...] = ()) -> "ValidationResult":
        return cls(ok=True, effects=tuple(effects), events=events)

    @classmethod
    def invalid(cls, error: str, *effects: Effect) -> "ValidationResult":
        return cls(ok=False, error=error, effects=tuple(effects))


@dataclass
class GameState:
    phase: Phase = Phase.SETUP
    deck: list[Card] = field(default_factory=list)
    hands: dict[str, list[Card]] = field(default_factory=_player_card_map)
    kept_cards: dict[str, list[Card]] = field(default_factory=_player_card_map)
    discarded_cards: dict[str, list[Card]] = field(default_factory=_player_card_map)
    board: list[Card] = field(default_factory=list)
    stacks: dict[str, int] = field(default_factory=lambda: _player_int_map(STARTING_STACK))
    pot: int = 0
    current_bets: dict[str, int] = field(default_factory=_player_int_map)
    folded: set[str] = field(default_factory=set)
    locked: set[str] = field(default_factory=set)
    revealed_cards: dict[str, list[Card]] = field(default_factory=_player_card_map)
    public_claims: list[PublicClaim] = field(default_factory=list)
    private_trade_logs: dict[str, list[TradeRecord]] = field(default_factory=lambda: {player: [] for player in PLAYERS})
    confidential_cards: dict[str, list[ConfidentialCardRecord]] = field(default_factory=lambda: {player: [] for player in PLAYERS})
    action_log: list[ActionLogEntry] = field(default_factory=list)


@dataclass(frozen=True)
class Observation:
    player: str
    phase: Phase
    my_hand: list[Card]
    my_kept_cards: list[Card] | None
    board: list[Card]
    pot: int
    stacks: dict[str, int]
    folded: set[str]
    locked: set[str]
    revealed_cards: dict[str, list[Card]]
    public_claims: list[PublicClaim]
    my_private_trade_log: list[TradeRecord]
    legal_actions: list[str]

    def to_public_dict(self) -> dict[str, Any]:
        return {
            "player": self.player,
            "phase": self.phase.value,
            "my_hand": cards_to_strings(self.my_hand),
            "my_kept_cards": None if self.my_kept_cards is None else cards_to_strings(self.my_kept_cards),
            "board": cards_to_strings(self.board),
            "pot": self.pot,
            "stacks": dict(self.stacks),
            "folded": sorted(self.folded),
            "locked": sorted(self.locked),
            "revealed_cards": {player: cards_to_strings(cards) for player, cards in self.revealed_cards.items()},
            "public_claims": [claim.to_dict() for claim in self.public_claims],
            "my_private_trade_log": [record.to_dict() for record in self.my_private_trade_log],
            "legal_actions": list(self.legal_actions),
        }
