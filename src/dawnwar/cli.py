from __future__ import annotations

import argparse

from dawnwar.cards import cards_to_strings
from dawnwar.simulation import run_game


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run Dawnwar AI simulations")
    parser.add_argument("--games", type=int, default=1)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--agent", choices=["heuristic", "random"], default="heuristic")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    for game_index in range(args.games):
        seed = None if args.seed is None else args.seed + game_index
        result = run_game(seed=seed, agent_kind=args.agent)
        print(f"Game {game_index + 1} seed={seed}")
        print(f"Board: {' '.join(cards_to_strings(result.board))}")
        print("Showdown:")
        for player, rank in result.showdown.items():
            print(f"  {player}: {rank.name} ({' '.join(cards_to_strings(rank.cards))})")
        print(f"Winner: {', '.join(result.winners)}")
        print(f"Final stacks: {result.state.stacks}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
