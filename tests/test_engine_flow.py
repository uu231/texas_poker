import subprocess
import sys

from dawnwar.cli import main
from dawnwar.rules import Phase
from dawnwar.simulation import run_game


def test_run_game_reaches_complete_showdown():
    result = run_game(seed=42, agent_kind="heuristic")

    assert result.state.phase == Phase.COMPLETE
    assert result.showdown
    assert result.winners
    assert result.board


def test_card_conservation_after_complete_game():
    result = run_game(seed=42, agent_kind="heuristic")
    state = result.state

    total = (
        len(state.deck)
        + sum(len(cards) for cards in state.hands.values())
        + sum(len(cards) for cards in state.kept_cards.values())
        + sum(len(cards) for cards in state.discarded_cards.values())
        + len(state.board)
    )

    assert total == 52


def test_stack_and_pot_conservation_after_settlement():
    result = run_game(seed=42, agent_kind="heuristic")

    assert result.state.pot == 0
    assert sum(result.state.stacks.values()) + result.state.pot == 400


def test_cli_main_runs_one_game(capsys):
    exit_code = main(["--games", "1", "--seed", "42", "--agent", "heuristic"])
    output = capsys.readouterr().out

    assert exit_code == 0
    assert "Winner" in output
    assert "Board" in output


def test_cli_module_invocation_runs_from_project_root():
    completed = subprocess.run(
        [sys.executable, "-m", "dawnwar.cli", "--games", "1", "--seed", "42", "--agent", "heuristic"],
        check=False,
        capture_output=True,
        text=True,
    )

    assert completed.returncode == 0
    assert "Winner" in completed.stdout
