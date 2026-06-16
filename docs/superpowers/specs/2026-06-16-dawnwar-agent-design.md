# Dawnwar Agent MVP Design

Date: 2026-06-16

## Goal

Build the first usable version of "战至天明 AI 模拟器" as a Python 3.11+
four-player imperfect-information poker trading simulator.

The MVP is a reliable simulation platform, not a training system. It includes:

- A command-line simulator.
- A lightweight Streamlit read-only viewer.
- Random and heuristic agents.
- A strict game engine, observation boundary, structured action system, and
  validation layer.
- Pytest coverage for card rules, privacy, trading, discard, evaluator, and
  complete game flow.

The first version does not include real OpenAI/Gemini calls, Monte Carlo equity,
RL training, complex betting, human manual play, or a full web backend.

## Chosen Approach

Use the "core simulator first + Streamlit read-only viewer" approach.

The simulator owns the rules and complete state. The Streamlit app is only a
viewer over structured simulation results. It shows public information and
player observations by default, and exposes a clearly labeled debug GameState
view only when a default-off debug switch is enabled.

This gives the project enough "platform" shape for inspection while keeping the
first version focused on correctness, privacy, and testability.

## Architecture

The package will live under `src/dawnwar/`.

Main boundaries:

- `GameState` is the only all-knowing state object. It stores hidden hands, deck
  order, discard piles, confidential trade records, stacks, pot, board, revealed
  cards, locks, folds, and logs.
- `Observation` is the only object passed to agents. It is generated from
  `GameState` by `make_observation(state, player)` and must never include other
  players' hidden hands, deck order, or private discard details.
- `Action` is the only thing agents return. Actions are structured data, not
  free-form natural-language commands.
- `Validator` does not mutate `GameState`. It checks legality and returns a
  `ValidationResult` with errors, penalties, events, and state-change effects.
- `Engine` is the state transition owner. It applies validated effects,
  advances phases, manages turn order, handles ante/deal/discard/board/showdown,
  and performs settlement.
- `Evaluator` compares poker hands. Final showdown uses each player's 5 kept
  cards plus 5 board cards, choosing the best 5-card hand out of 10.
- `simulation.py` provides one shared API for CLI and Streamlit.

## Module Layout

```text
pyproject.toml
README.md
.env.example
app.py
src/
  dawnwar/
    __init__.py
    cards.py
    rules.py
    state.py
    actions.py
    validator.py
    evaluator.py
    observation.py
    engine.py
    simulation.py
    cli.py
    agents/
      __init__.py
      base.py
      random_agent.py
      heuristic_agent.py
      llm_agent.py
tests/
  test_cards.py
  test_deck.py
  test_observation_privacy.py
  test_trade_validation.py
  test_discard.py
  test_evaluator.py
  test_engine_flow.py
  test_agents.py
```

## Data Model

### Cards and Rules

`Card` is immutable and represented by rank and suit:

```python
Card(rank="A", suit="S")
```

String form uses compact IDs such as `AS`, `KH`, `TD`, and `3C`.

The card classification rules must follow the README exactly:

- Small: `2,3,4,5`
- Middle: `6,7,8,9,T`
- Big: `J,Q,K,A`
- Number cards: `2,3,4,5,7,8,9,T`
- Face cards: `J,Q,K`
- Prime cards: `2,3,5,7`
- Composite cards: `4,6,8,9,T`
- Even cards: `2,4,6,8,T,Q`; `A` is not even
- Odd cards: `3,5,7,9,J,K`; `A` is not odd
- Red suits: `H,D`
- Black suits: `S,C`

Important non-obvious cases:

- `6` is composite but not a number card.
- `Q` is even.
- `T` is even, composite, and a number card.
- `A` is neither odd nor even.

### GameState

`GameState` stores true state:

- `phase`
- `deck`
- `hands`
- `kept_cards`
- `discarded_cards`
- `board`
- `stacks`
- `pot`
- `current_bets`
- `folded`
- `locked`
- `revealed_cards`
- `public_claims`
- `private_trade_logs`
- `confidential_cards`
- `action_log`

Players are fixed as `SB`, `BB`, `UTG`, and `D`.

### Observation

`Observation` contains only what the selected player may know:

- `player`
- `phase`
- `my_hand`
- `my_kept_cards`
- `board`
- `pot`
- `stacks`
- `folded`
- `locked`
- `revealed_cards`
- `public_claims`
- `my_private_trade_log`
- `legal_actions`

Privacy tests must serialize observations to JSON and assert that hidden cards,
deck order, and unrelated private logs are absent.

### Actions

MVP actions:

- `pass`
- `lock_hand`
- `reveal_cards`
- `propose_trade`
- `discard`
- `check`
- `fold`

Trade actions must be structured:

```json
{
  "action": "propose_trade",
  "target": "BB",
  "offer_cards": ["7H"],
  "offer_condition": {
    "color": "red",
    "rank_class": "middle"
  },
  "request": {
    "count": 1,
    "condition": {
      "color": "black",
      "rank_class": "big"
    }
  },
  "public_message": "I offer a red middle card for one black big card."
}
```

The first version supports structured trades without a full negotiation
protocol. `offer_condition` is the formal description that Validator checks
against `offer_cards`; `public_message` is display text and is not parsed as a
rule source. If `offer_cards` do not satisfy `offer_condition`, the trade fails
and produces a 10bb penalty effect.

The MVP uses immediate auto-resolution for valid trade proposals: if the target
player owns enough cards satisfying `request.condition`, Engine trades the
offered cards for the first deterministic matching set from the target's hand.
If no matching target cards exist, the proposal is rejected with no card
movement and no penalty. Information trades are represented by data structures
only and are not fully implemented in the MVP.

## Validator Boundary

`Validator` is pure with respect to `GameState`: it does not apply mutations.

It checks:

- The action is legal for the current phase.
- Offered cards are owned by the acting player.
- Revealed cards are owned by the acting player.
- Reveals do not violate confidentiality restrictions.
- Discard contains exactly 5 cards and all cards are owned by the player.
- Trade card counts match `request.count`.
- Trade effects preserve 10 cards per player during the trading phase.
- `offer_condition` matches the offered cards for supported structured
  descriptors.
- Invalid formal trade descriptions produce a 10bb penalty effect.

It returns `ValidationResult`:

- `ok`
- `error`
- `penalty`
- `events`
- `effects`

`Engine` consumes the result and applies effects.

## Game Flow

One game runs as follows:

1. Initialize players `SB`, `BB`, `UTG`, and `D` with `100bb`.
2. Collect `10bb` ante from each player. Pot becomes `40bb`.
3. Shuffle and deal 10 cards to each player. Deck has 12 cards left.
4. Run trading turns. Each turn:
   - Generate the current player's Observation.
   - Ask the player's agent for an Action.
   - Validate the Action.
   - Engine applies validated effects and logs the result.
5. End trading when any of these is true:
   - All players are locked.
   - Maximum trading turns is reached.
   - Consecutive pass threshold is reached.
6. Discard phase: each player discards exactly 5 cards and keeps exactly 5.
7. Deal 5 public board cards.
8. Betting is skipped in MVP except for minimal `check`/`fold` actions if
   needed by the phase model.
9. Showdown: each active player evaluates best 5 out of kept 5 plus board 5.
10. Winner receives the pot. Ties split the pot; any odd remainder is assigned
    by stable player order.
11. Return a structured simulation result for CLI and Streamlit.

## Agents

### RandomAgent

Used for flow testing. It produces legal structured actions:

- Trading: `pass`, `lock_hand`, occasional legal reveal.
- Discard: random 5-card discard.
- Showdown/betting support: `check` or `fold` only when legal.

### HeuristicAgent

Simple strategy:

- Prefer keeping pairs, trips, flush potential, and straight potential.
- Trade or discard low-value isolated cards first.
- Lock earlier when the current hand is strong.
- During discard, choose the 5-card subset that gives the best current
  evaluator score.

### LLMAgent

MVP only provides the interface and fallback pattern. It does not perform real
API calls.

Rules:

- It only receives Observation.
- It never receives GameState.
- It must output structured Action JSON.
- Any future API failure, parse error, schema error, or illegal action falls
  back to HeuristicAgent.

## CLI

Command:

```bash
python -m dawnwar.cli --games 1 --seed 42
```

Output:

- Game seed and player setup.
- Public action log.
- Trading actions.
- Discard summaries without leaking hidden discarded cards to the wrong
  perspective.
- Board cards.
- Each player's final best hand at showdown.
- Winner and pot settlement.

## Streamlit Viewer

The root-level `app.py` provides a read-only viewer.

Controls:

- Seed input.
- Agent type selector.
- Run One Game button.
- Debug mode toggle, default off.

Views:

- Public table summary: phase, pot, board, revealed cards, public claims,
  stacks, winner.
- Timeline: trading, locks, discards, board, showdown, settlement.
- Player Observation viewer: choose `SB`, `BB`, `UTG`, or `D` and inspect only
  that player's Observation.
- Debug GameState viewer: visible only when debug mode is enabled and clearly
  labeled as all-knowing internal state.

The Streamlit app must reuse `simulation.py`; it should not implement separate
game rules.

## Tests

Required test groups:

- `test_cards.py`: classification rules and special cases.
- `test_deck.py`: 52 unique cards; 4 players dealt 10 each leaves 12.
- `test_observation_privacy.py`: no hidden hands, deck order, unrelated private
  logs, or other players' discard piles in Observation JSON.
- `test_trade_validation.py`: missing offered cards, unequal trade counts,
  false descriptions with 10bb penalty, legal trade effects, confidentiality
  reveal restrictions.
- `test_discard.py`: discard exactly 5, cannot discard unowned cards, kept cards
  exactly 5.
- `test_evaluator.py`: standard poker hand ordering and `best_5_of_10`.
- `test_engine_flow.py`: complete game reaches showdown, card conservation,
  stack plus pot conservation, winner settlement.
- `test_agents.py`: RandomAgent and HeuristicAgent return structured legal
  actions for relevant phases.

## Acceptance Criteria

- `pytest` passes.
- `python -m dawnwar.cli --games 1 --seed 42` runs a complete game.
- Streamlit can run with `streamlit run app.py` and display a completed game.
- Observations never leak hidden GameState data.
- Trade and discard rules are enforced by Validator results and applied only by
  Engine.
- The evaluator compares final hands using best 5 out of 10 cards.

## Out of Scope for MVP

- Real OpenAI/Gemini clients.
- Monte Carlo equity estimator.
- RL training.
- Full information-trade validation.
- Complex betting rounds.
- Human manual gameplay.
- Full interactive web backend.
