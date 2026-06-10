"""
pages/leaderboard.py
--------------------
Ranked leaderboard of all players with total points,
correct winners, and exact scores.
"""

import streamlit as st
from database import get_leaderboard


def show():
    st.title("🏆 Leaderboard")
    st.markdown("See who's leading the tipping competition!")
    st.divider()

    rows = get_leaderboard()

    if not rows:
        st.info("No scores yet — predictions are still being collected!")
        return

    medals = {1: "🥇", 2: "🥈", 3: "🥉"}

    for rank, player in enumerate(rows, start=1):
        medal = medals.get(rank, f"**#{rank}**")
        is_me = player["username"] == st.session_state.user["username"]

        with st.container(border=True):
            col_rank, col_name, col_pts, col_stats = st.columns([1, 3, 2, 3])

            with col_rank:
                st.markdown(f"### {medal}")

            with col_name:
                name = f"**{player['username']}**"
                if is_me:
                    name += " ← you"
                st.markdown(name)

            with col_pts:
                st.metric("Points", player["total_points"])

            with col_stats:
                st.caption(
                    f"✅ Correct winners: **{player['correct_winners']}**  \n"
                    f"🎯 Exact scores: **{player['exact_scores']}**"
                )

    st.divider()
    st.caption(
        "**Group stage:** Exact score = 3 pts | Correct winner/draw = 1 pt  \n"
        "**Knockout:** Same + up to +2 bonus pts for penalty prediction (max 5 pts)"
    )
