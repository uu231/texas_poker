from __future__ import annotations

from dawnwar.actions import ActionType
from dawnwar.rules import Phase
from dawnwar.state import GameState, Observation


def legal_actions_for_phase(phase: Phase) -> list[str]:
    if phase == Phase.TRADING:
        return [
            ActionType.PASS.value,
            ActionType.LOCK_HAND.value,
            ActionType.REVEAL_CARDS.value,
            ActionType.PROPOSE_TRADE.value,
        ]
    if phase == Phase.DISCARD:
        return [ActionType.DISCARD.value]
    if phase == Phase.SHOWDOWN:
        return [ActionType.CHECK.value, ActionType.FOLD.value]
    return []


def make_observation(state: GameState, player: str) -> Observation:
    kept = state.kept_cards.get(player) or None
    return Observation(
        player=player,
        phase=state.phase,
        my_hand=list(state.hands.get(player, [])),
        my_kept_cards=None if kept is None else list(kept),
        board=list(state.board),
        pot=state.pot,
        stacks=dict(state.stacks),
        folded=set(state.folded),
        locked=set(state.locked),
        revealed_cards={owner: list(cards) for owner, cards in state.revealed_cards.items() if cards},
        public_claims=list(state.public_claims),
        my_private_trade_log=list(state.private_trade_logs.get(player, [])),
        legal_actions=legal_actions_for_phase(state.phase),
    )
