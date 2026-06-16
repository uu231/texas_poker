from __future__ import annotations

from dawnwar.actions import Action, ActionType, CardCondition
from dawnwar.cards import Card, is_big, is_black, is_middle, is_red, is_small
from dawnwar.rules import Phase
from dawnwar.state import (
    DiscardEffect,
    FoldEffect,
    GameState,
    LockEffect,
    PenaltyEffect,
    RevealEffect,
    TradeEffect,
    ValidationResult,
)


def card_matches_condition(card: Card, condition: CardCondition | None) -> bool:
    if condition is None:
        return True
    if condition.color == "red" and not is_red(card):
        return False
    if condition.color == "black" and not is_black(card):
        return False
    if condition.rank_class == "small" and not is_small(card):
        return False
    if condition.rank_class == "middle" and not is_middle(card):
        return False
    if condition.rank_class == "big" and not is_big(card):
        return False
    if condition.suit is not None and card.suit != condition.suit:
        return False
    if condition.rank is not None and card.rank != condition.rank:
        return False
    return True


def _owns_cards(state: GameState, player: str, cards: tuple[Card, ...]) -> bool:
    hand = state.hands.get(player, [])
    return all(card in hand for card in cards)


def _first_matching_cards(hand: list[Card], condition: CardCondition | None, count: int) -> tuple[Card, ...]:
    matches = [card for card in hand if card_matches_condition(card, condition)]
    return tuple(matches[:count]) if len(matches) >= count else ()


def _is_confidential(state: GameState, player: str, card: Card) -> bool:
    return any(record.card == card for record in state.confidential_cards.get(player, []))


def _validate_trade(state: GameState, player: str, action: Action) -> ValidationResult:
    if state.phase != Phase.TRADING:
        return ValidationResult.invalid("trade is only legal during trading")
    if action.target is None or action.target == player:
        return ValidationResult.invalid("trade target must be another player")
    if not action.offer_cards:
        return ValidationResult.invalid("trade must offer at least one card")
    if not _owns_cards(state, player, action.offer_cards):
        return ValidationResult.invalid("actor does not own offered cards")
    if action.request is None:
        return ValidationResult.invalid("trade request is required")
    if len(action.offer_cards) != action.request.count:
        return ValidationResult.invalid("trade must be equal count")
    if not all(card_matches_condition(card, action.offer_condition) for card in action.offer_cards):
        return ValidationResult.invalid(
            "offered cards do not match formal description",
            PenaltyEffect(player=player, amount=10, reason="false trade description"),
        )

    target_cards = _first_matching_cards(state.hands.get(action.target, []), action.request.condition, action.request.count)
    if not target_cards:
        return ValidationResult.invalid("target has no matching cards")
    return ValidationResult.valid(
        TradeEffect(actor=player, target=action.target, offer_cards=action.offer_cards, target_cards=target_cards)
    )


def _validate_reveal(state: GameState, player: str, action: Action) -> ValidationResult:
    if state.phase != Phase.TRADING:
        return ValidationResult.invalid("reveal is only legal during trading")
    if not action.cards:
        return ValidationResult.invalid("reveal must include cards")
    if not _owns_cards(state, player, action.cards):
        return ValidationResult.invalid("player does not own revealed cards")
    for card in action.cards:
        if _is_confidential(state, player, card):
            return ValidationResult.invalid("cannot reveal confidential traded card")
    return ValidationResult.valid(RevealEffect(player=player, cards=action.cards))


def _validate_discard(state: GameState, player: str, action: Action) -> ValidationResult:
    if state.phase != Phase.DISCARD:
        return ValidationResult.invalid("discard is only legal during discard phase")
    if len(action.cards) != 5:
        return ValidationResult.invalid("discard must contain exactly 5 cards")
    if not _owns_cards(state, player, action.cards):
        return ValidationResult.invalid("player does not own discard cards")
    return ValidationResult.valid(DiscardEffect(player=player, cards=action.cards))


def validate_action(state: GameState, player: str, action: Action) -> ValidationResult:
    if action.action == ActionType.PROPOSE_TRADE:
        return _validate_trade(state, player, action)
    if action.action == ActionType.REVEAL_CARDS:
        return _validate_reveal(state, player, action)
    if action.action == ActionType.DISCARD:
        return _validate_discard(state, player, action)
    if action.action == ActionType.LOCK_HAND:
        if state.phase != Phase.TRADING:
            return ValidationResult.invalid("lock is only legal during trading")
        return ValidationResult.valid(LockEffect(player=player))
    if action.action == ActionType.PASS:
        if state.phase != Phase.TRADING:
            return ValidationResult.invalid("pass is only legal during trading")
        return ValidationResult.valid()
    if action.action == ActionType.FOLD:
        return ValidationResult.valid(FoldEffect(player=player))
    if action.action == ActionType.CHECK:
        return ValidationResult.valid()
    return ValidationResult.invalid(f"unsupported action: {action.action}")
