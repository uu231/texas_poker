from __future__ import annotations

from dawnwar.cards import cards_to_strings
from dawnwar.observation import make_observation
from dawnwar.simulation import run_game


def main() -> None:
    import streamlit as st

    st.set_page_config(page_title="Dawnwar Agent", layout="wide")
    st.title("战至天明 AI 模拟器")

    seed = st.number_input("Seed", value=42, step=1)
    agent_kind = st.selectbox("Agent", ["heuristic", "random"], index=0)
    debug = st.toggle("Debug GameState", value=False)

    if st.button("Run One Game") or "result" not in st.session_state:
        st.session_state.result = run_game(seed=int(seed), agent_kind=agent_kind)

    result = st.session_state.result
    summary = result.public_summary()

    left, right = st.columns(2)
    with left:
        st.subheader("Public Table")
        st.write(f"Board: {' '.join(summary['board'])}")
        st.write(f"Winners: {', '.join(summary['winners'])}")
        st.write("Stacks")
        st.json(summary["stacks"])
    with right:
        st.subheader("Showdown")
        st.json(summary["showdown"])

    st.subheader("Timeline")
    st.code("\n".join(summary["timeline"]))

    st.subheader("Player Observation")
    player = st.selectbox("Player", ["SB", "BB", "UTG", "D"], index=0)
    st.json(make_observation(result.state, player).to_public_dict())

    if debug:
        st.subheader("Debug: GameState")
        st.json(
            {
                "phase": result.state.phase.value,
                "deck": cards_to_strings(result.state.deck),
                "hands": {player: cards_to_strings(cards) for player, cards in result.state.hands.items()},
                "kept_cards": {player: cards_to_strings(cards) for player, cards in result.state.kept_cards.items()},
                "discarded_cards": {
                    player: cards_to_strings(cards) for player, cards in result.state.discarded_cards.items()
                },
                "board": cards_to_strings(result.state.board),
                "pot": result.state.pot,
            }
        )


if __name__ == "__main__":
    main()
