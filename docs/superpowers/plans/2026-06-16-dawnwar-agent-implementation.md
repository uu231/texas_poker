# Dawnwar Agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Dawnwar MVP simulator with CLI, Streamlit viewer, structured agents, strict observations, validator/effect separation, and pytest coverage.

**Architecture:** The Python package under `src/dawnwar/` owns all game rules. Agents only receive `Observation`; `Validator` returns validation effects without mutating state; `Engine` applies effects and produces a `SimulationResult` shared by CLI and Streamlit.

**Tech Stack:** Python 3.11+, dataclasses, argparse, pytest, optional Streamlit viewer.

---

## File Structure

- Create `pyproject.toml`: package metadata, pytest config, console script, Python path setup.
- Create `.env.example`: future API key placeholders without real secrets.
- Create `app.py`: Streamlit read-only viewer that imports `dawnwar.simulation`.
- Create `src/dawnwar/cards.py`: immutable cards, deck creation, parse/display, classification helpers.
- Create `src/dawnwar/rules.py`: constants, players, phases, ranks, turn limits.
- Create `src/dawnwar/actions.py`: action enums and structured action dataclasses.
- Create `src/dawnwar/state.py`: GameState, Observation, logs, validation/effect/result models.
- Create `src/dawnwar/observation.py`: privacy-preserving observation generation and JSON conversion.
- Create `src/dawnwar/validator.py`: pure action validation and effect creation.
- Create `src/dawnwar/evaluator.py`: 5-card evaluator and best-5-of-10 logic.
- Create `src/dawnwar/engine.py`: setup, turn loop, effect application, discard, board, showdown, settlement.
- Create `src/dawnwar/simulation.py`: high-level `run_game` API and agent factory.
- Create `src/dawnwar/cli.py`: command-line entry point.
- Create `src/dawnwar/agents/base.py`: base Agent interface.
- Create `src/dawnwar/agents/random_agent.py`: legal random actions.
- Create `src/dawnwar/agents/heuristic_agent.py`: simple deterministic strategy.
- Create `src/dawnwar/agents/llm_agent.py`: interface placeholder with heuristic fallback.
- Create tests under `tests/` matching the design spec.

## Tasks

### Task 1: Project Skeleton and Card Rules

**Files:**
- Create: `pyproject.toml`
- Create: `.env.example`
- Create: `src/dawnwar/__init__.py`
- Create: `src/dawnwar/rules.py`
- Create: `src/dawnwar/cards.py`
- Test: `tests/test_cards.py`
- Test: `tests/test_deck.py`

- [ ] **Step 1: Write failing tests for card classification and deck shape**

Create tests that assert:

```python
from dawnwar.cards import Card, create_deck, is_composite_card, is_even_card, is_face_card, is_number_card, is_odd_card, is_prime_card


def test_special_card_classification_rules():
    assert not is_odd_card(Card.from_str("AS"))
    assert not is_even_card(Card.from_str("AS"))
    assert is_even_card(Card.from_str("QH"))
    assert is_even_card(Card.from_str("TD"))
    assert is_composite_card(Card.from_str("TD"))
    assert is_composite_card(Card.from_str("6C"))
    assert not is_number_card(Card.from_str("6C"))
    assert is_face_card(Card.from_str("JS"))
    assert is_face_card(Card.from_str("QH"))
    assert is_face_card(Card.from_str("KD"))
    assert is_prime_card(Card.from_str("7S"))


def test_deck_has_52_unique_cards_and_deal_shape():
    deck = create_deck()
    assert len(deck) == 52
    assert len(set(deck)) == 52
    hands = [deck[i * 10:(i + 1) * 10] for i in range(4)]
    remaining = deck[40:]
    assert all(len(hand) == 10 for hand in hands)
    assert len(remaining) == 12
```

- [ ] **Step 2: Run the tests and verify they fail because package code is missing**

Run: `pytest tests/test_cards.py tests/test_deck.py -q`

Expected: FAIL with import errors for `dawnwar`.

- [ ] **Step 3: Implement minimal package metadata, constants, and cards**

Implement:

```python
RANKS = ("2", "3", "4", "5", "6", "7", "8", "9", "T", "J", "Q", "K", "A")
SUITS = ("S", "H", "D", "C")

@dataclass(frozen=True, order=True)
class Card:
    rank: str
    suit: str

    @classmethod
    def from_str(cls, value: str) -> "Card":
        ...

def create_deck() -> list[Card]:
    return [Card(rank, suit) for suit in SUITS for rank in RANKS]
```

Add exact classifier sets from the spec.

- [ ] **Step 4: Run card tests and verify they pass**

Run: `pytest tests/test_cards.py tests/test_deck.py -q`

Expected: 2 passed.

### Task 2: State, Actions, Observations, and Privacy

**Files:**
- Create: `src/dawnwar/actions.py`
- Create: `src/dawnwar/state.py`
- Create: `src/dawnwar/observation.py`
- Test: `tests/test_observation_privacy.py`

- [ ] **Step 1: Write failing privacy tests**

Create a GameState with known hidden cards. Assert SB's observation JSON includes SB hand but not BB hand, deck order, or BB discard pile; assert public revealed cards are visible.

- [ ] **Step 2: Run privacy tests and verify they fail because state/observation modules are missing**

Run: `pytest tests/test_observation_privacy.py -q`

Expected: FAIL with import errors.

- [ ] **Step 3: Implement dataclasses and observation filtering**

Implement `ActionType`, `CardCondition`, `TradeRequest`, `Action`, `GameState`, `Observation`, `ActionLogEntry`, `TradeRecord`, `ConfidentialCardRecord`, and `make_observation`.

`Observation.to_public_dict()` must serialize cards as compact strings and include only `my_hand`, `my_kept_cards`, public fields, and the selected player's private log.

- [ ] **Step 4: Run privacy tests and verify they pass**

Run: `pytest tests/test_observation_privacy.py -q`

Expected: privacy tests pass.

### Task 3: Evaluator

**Files:**
- Create: `src/dawnwar/evaluator.py`
- Test: `tests/test_evaluator.py`

- [ ] **Step 1: Write failing evaluator tests**

Test standard ordering:

```python
assert evaluate_5_cards(cards("AS KS QS JS TS")) > evaluate_5_cards(cards("9S 8S 7S 6S 5S"))
assert evaluate_5_cards(cards("9S 8S 7S 6S 5S")) > evaluate_5_cards(cards("AS AH AD AC 2S"))
...
```

Also test `best_5_of_10` chooses a royal flush from ten cards.

- [ ] **Step 2: Run evaluator tests and verify they fail because evaluator code is missing**

Run: `pytest tests/test_evaluator.py -q`

Expected: FAIL with import errors.

- [ ] **Step 3: Implement hand ranking**

Create an ordered `HandRank` dataclass containing category, tiebreakers, name, and best cards. Support royal flush, straight flush, four of a kind, full house, flush, straight including wheel, three of a kind, two pair, one pair, and high card.

- [ ] **Step 4: Run evaluator tests and verify they pass**

Run: `pytest tests/test_evaluator.py -q`

Expected: evaluator tests pass.

### Task 4: Validator Effects

**Files:**
- Create: `src/dawnwar/validator.py`
- Test: `tests/test_trade_validation.py`
- Test: `tests/test_discard.py`

- [ ] **Step 1: Write failing validator tests**

Test:

- Cannot trade cards the actor does not own.
- Unequal trade counts are invalid.
- Offered cards not matching `offer_condition` produce `PenaltyEffect(amount=10)`.
- Valid trade returns a `TradeEffect` and leaves mutation to Engine.
- Confidential cards cannot be revealed.
- Discard must contain exactly 5 owned cards.

- [ ] **Step 2: Run validator tests and verify they fail because validator code is missing**

Run: `pytest tests/test_trade_validation.py tests/test_discard.py -q`

Expected: FAIL with import errors or missing validation behavior.

- [ ] **Step 3: Implement pure validation**

Implement `validate_action(state, player, action) -> ValidationResult`. Ensure it returns effects and never changes `state`.

- [ ] **Step 4: Run validator tests and verify they pass**

Run: `pytest tests/test_trade_validation.py tests/test_discard.py -q`

Expected: validator tests pass.

### Task 5: Agents

**Files:**
- Create: `src/dawnwar/agents/__init__.py`
- Create: `src/dawnwar/agents/base.py`
- Create: `src/dawnwar/agents/random_agent.py`
- Create: `src/dawnwar/agents/heuristic_agent.py`
- Create: `src/dawnwar/agents/llm_agent.py`
- Test: `tests/test_agents.py`

- [ ] **Step 1: Write failing agent tests**

Assert RandomAgent and HeuristicAgent return structured `Action` objects legal for trading and discard observations. Assert LLMAgent delegates to HeuristicAgent when no client is configured.

- [ ] **Step 2: Run agent tests and verify they fail because agent code is missing**

Run: `pytest tests/test_agents.py -q`

Expected: FAIL with import errors.

- [ ] **Step 3: Implement agents**

Implement BaseAgent protocol, RandomAgent, HeuristicAgent using evaluator for discard choices, and LLMAgent fallback.

- [ ] **Step 4: Run agent tests and verify they pass**

Run: `pytest tests/test_agents.py -q`

Expected: agent tests pass.

### Task 6: Engine, Simulation, CLI, and Streamlit Viewer

**Files:**
- Create: `src/dawnwar/engine.py`
- Create: `src/dawnwar/simulation.py`
- Create: `src/dawnwar/cli.py`
- Create: `app.py`
- Test: `tests/test_engine_flow.py`

- [ ] **Step 1: Write failing engine flow tests**

Test:

- `run_game(seed=42)` reaches showdown.
- Total cards across deck, hands, kept, discarded, and board remain 52.
- Total stacks plus pot remains 400 before and after settlement, and final pot is 0.
- CLI can be invoked as a module through its `main` function.

- [ ] **Step 2: Run engine tests and verify they fail because engine code is missing**

Run: `pytest tests/test_engine_flow.py -q`

Expected: FAIL with import errors.

- [ ] **Step 3: Implement engine and simulation API**

Implement setup, ante, shuffle/deal, trading loop, discard phase, board deal, showdown, settlement, and structured result.

- [ ] **Step 4: Implement CLI**

Use argparse for `--games`, `--seed`, and `--agent`, print public summaries and final winners.

- [ ] **Step 5: Implement Streamlit viewer**

Use `run_game` and show public summary, timeline, player observation selector, and default-off debug GameState viewer.

- [ ] **Step 6: Run engine tests and CLI smoke**

Run:

```bash
pytest tests/test_engine_flow.py -q
python -m dawnwar.cli --games 1 --seed 42
```

Expected: tests pass and CLI exits 0 with a winner summary.

### Task 7: Full Verification

**Files:**
- All created files.

- [ ] **Step 1: Run all tests**

Run: `pytest -q`

Expected: all tests pass.

- [ ] **Step 2: Run CLI smoke**

Run: `python -m dawnwar.cli --games 1 --seed 42`

Expected: complete game log with board, showdown, winner, and final stacks.

- [ ] **Step 3: Report limitations**

Report that Streamlit was implemented but not browser-smoke-tested unless `streamlit run app.py` was actually launched.

## Self-Review

- Spec coverage: covered cards, state, observation privacy, structured actions, pure validator, engine-owned state updates, evaluator, agents, CLI, Streamlit, and tests.
- Placeholder scan: no unresolved scope markers remain; LLMAgent is intentionally an interface fallback per MVP scope.
- Type consistency: `GameState`, `Observation`, `Action`, `ValidationResult`, and effect names are used consistently across tasks.

## Execution Choice

The user already approved continuing after the design phase. Execute this plan inline in the current session using `superpowers:executing-plans` and TDD. This workspace is not a git repository, so commit steps are omitted.
