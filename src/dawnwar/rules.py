from __future__ import annotations

from enum import StrEnum

RANKS: tuple[str, ...] = ("2", "3", "4", "5", "6", "7", "8", "9", "T", "J", "Q", "K", "A")
SUITS: tuple[str, ...] = ("S", "H", "D", "C")
PLAYERS: tuple[str, ...] = ("SB", "BB", "UTG", "D")

STARTING_STACK = 100
ANTE = 10
MAX_TRADING_TURNS = 40
MAX_CONSECUTIVE_PASSES = 8

RANK_VALUE: dict[str, int] = {rank: index + 2 for index, rank in enumerate(RANKS)}


class Phase(StrEnum):
    SETUP = "setup"
    TRADING = "trading"
    DISCARD = "discard"
    SHOWDOWN = "showdown"
    COMPLETE = "complete"
