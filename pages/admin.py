"""
pages/admin.py
--------------
Admin interface for:
  • Adding new matches (group or knockout)
  • Entering actual results (with penalty support for knockout)
  • Viewing per-match prediction summaries
  • Leaderboard
"""

import streamlit as st
from database import (
    get_all_matches, add_match, set_result, lock_match,
    get_match_predictions_summary, get_leaderboard,
)


def show(page: str):
    if page == "🏟️ Manage Matches":
        _manage_matches()
    elif page == "📥 Enter Results":
        _enter_results()
    elif page == "🏆 Leaderboard":
        _leaderboard()


# ── Manage Matches ─────────────────────────────────────────────────────────────

def _manage_matches():
    st.title("🏟️ Manage Matches")
    st.divider()

    with st.expander("➕ Add a new match", expanded=False):
        col1, col2 = st.columns(2)
        with col1:
            home       = st.text_input("Home team")
            away       = st.text_input("Away team")
            match_type = st.radio("Match type", ["group", "knockout"], horizontal=True)
        with col2:
            group = st.text_input("Group / Round", placeholder="e.g. Group A or Quarter Final")
            date  = st.text_input("Date & time", placeholder="2026-06-15 18:00")

        if st.button("Add match", type="primary"):
            if home and away and date:
                add_match(home, away, date, group, match_type)
                st.success(f"Match added: {home} vs {away} ({match_type})")
                st.rerun()
            else:
                st.error("Please fill in Home team, Away team, and Date & time.")

    st.divider()
    st.subheader("All matches")
    matches = get_all_matches()

    if not matches:
        st.info("No matches yet. Add one above!")
        return

    for m in matches:
        with st.container(border=True):
            col_info, col_score, col_lock = st.columns([4, 3, 2])

            with col_info:
                ko_tag = "  🥊" if m["match_type"] == "knockout" else ""
                st.markdown(f"**{m['home_team']} vs {m['away_team']}**{ko_tag}")
                st.caption(f"🕐 {m['match_time']}  ·  {m['group_name']}")

            with col_score:
                if m["home_goals"] is not None:
                    result_str = f"**{m['home_goals']} – {m['away_goals']}**"
                    if m.get("went_to_penalties"):
                        pw      = m["penalty_winner"]
                        pw_name = m["home_team"] if pw == "home" else m["away_team"]
                        result_str += f"  (pens: {pw_name})"
                    st.markdown(result_str)
                else:
                    st.caption("No result yet")

            with col_lock:
                if m["is_locked"]:
                    st.caption("🔒 Locked")
                else:
                    if st.button("🔒 Lock", key=f"lock_{m['id']}",
                                 help="Prevent new predictions"):
                        lock_match(m["id"])
                        st.rerun()


# ── Enter Results ──────────────────────────────────────────────────────────────

def _enter_results():
    st.title("📥 Enter Match Results")
    st.markdown(
        "Enter the final score for completed matches. "
        "Points are calculated automatically for all players."
    )
    st.divider()

    matches = get_all_matches()
    if not matches:
        st.info("No matches yet.")
        return

    for m in matches:
        is_knockout = m["match_type"] == "knockout"

        with st.container(border=True):
            ko_tag = "  🥊 Knockout" if is_knockout else ""
            st.markdown(f"**{m['home_team']} vs {m['away_team']}**{ko_tag}  —  {m['match_time']}")

            # If result already entered, show it with an edit toggle
            if m["home_goals"] is not None:
                result_str = f"✅ **{m['home_goals']} – {m['away_goals']}**"
                if m.get("went_to_penalties"):
                    pw      = m["penalty_winner"]
                    pw_name = m["home_team"] if pw == "home" else m["away_team"]
                    result_str += f"  |  🥅 Penalties → {pw_name} wins"
                st.success(result_str)
                if not st.checkbox("Edit result", key=f"edit_{m['id']}"):
                    _show_predictions_for_match(m)
                    continue

            # ── Score inputs ───────────────────────────────────────────────────
            col_h, col_dash, col_a = st.columns([3, 1, 3])
            with col_h:
                hg = st.number_input(
                    m["home_team"], min_value=0, max_value=20,
                    value=m["home_goals"] if m["home_goals"] is not None else 0,
                    key=f"rh_{m['id']}",
                )
            with col_dash:
                st.markdown("### –")
            with col_a:
                ag = st.number_input(
                    m["away_team"], min_value=0, max_value=20,
                    value=m["away_goals"] if m["away_goals"] is not None else 0,
                    key=f"ra_{m['id']}",
                )

            # ── Knockout: penalty inputs ───────────────────────────────────────
            went_to_pens = False
            pen_winner   = None

            if is_knockout:
                st.markdown("---")
                current_pens = bool(m.get("went_to_penalties"))
                went_to_pens = st.checkbox(
                    "🥅 Match went to penalties?",
                    value=current_pens,
                    key=f"pens_result_{m['id']}",
                )
                if went_to_pens:
                    current_pw  = m.get("penalty_winner") or "home"
                    pen_options = [m["home_team"], m["away_team"]]
                    pen_default = 0 if current_pw == "home" else 1
                    pen_choice  = st.radio(
                        "Who won the shootout?",
                        pen_options,
                        index=pen_default,
                        key=f"pen_winner_{m['id']}",
                        horizontal=True,
                    )
                    pen_winner = "home" if pen_choice == m["home_team"] else "away"

            # ── Save button ────────────────────────────────────────────────────
            if st.button("💾 Save result", key=f"res_{m['id']}", type="primary"):
                # Validate: knockout with level score must have penalties
                if is_knockout and hg == ag and not went_to_pens:
                    st.error(
                        "In a knockout match a level score after extra time "
                        "must go to penalties. Please tick the penalties box."
                    )
                else:
                    set_result(m["id"], hg, ag, went_to_pens, pen_winner)
                    st.success("Result saved and points calculated! ✅")
                    st.rerun()

            _show_predictions_for_match(m)


def _show_predictions_for_match(match: dict):
    """Expandable table of what each player predicted."""
    preds       = get_match_predictions_summary(match["id"])
    is_knockout = match["match_type"] == "knockout"

    if not preds:
        st.caption("No predictions submitted for this match.")
        return

    with st.expander(f"👥 {len(preds)} prediction(s) submitted"):
        if is_knockout:
            cols = st.columns([3, 2, 2, 2, 2])
            cols[0].markdown("**Player**")
            cols[1].markdown("**Score**")
            cols[2].markdown("**Penalties?**")
            cols[3].markdown("**Pen winner**")
            cols[4].markdown("**Points**")
            for p in preds:
                c1, c2, c3, c4, c5 = st.columns([3, 2, 2, 2, 2])
                c1.write(p["username"])
                c2.write(f"{p['pred_home_goals']} – {p['pred_away_goals']}")
                c3.write("Yes" if p["pred_penalties"] else "No")
                if p["pred_penalty_winner"]:
                    pw_name = match["home_team"] if p["pred_penalty_winner"] == "home" else match["away_team"]
                    c4.write(pw_name)
                else:
                    c4.write("—")
                pts = p["points_earned"]
                c5.write("–" if pts is None else str(pts))
        else:
            cols = st.columns([3, 2, 2])
            cols[0].markdown("**Player**")
            cols[1].markdown("**Prediction**")
            cols[2].markdown("**Points**")
            for p in preds:
                c1, c2, c3 = st.columns([3, 2, 2])
                c1.write(p["username"])
                c2.write(f"{p['pred_home_goals']} – {p['pred_away_goals']}")
                pts = p["points_earned"]
                c3.write("–" if pts is None else str(pts))


# ── Leaderboard ────────────────────────────────────────────────────────────────

def _leaderboard():
    st.title("🏆 Leaderboard")
    st.divider()

    rows = get_leaderboard()
    if not rows:
        st.info("No results to show yet.")
        return

    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    for rank, player in enumerate(rows, start=1):
        with st.container(border=True):
            c1, c2, c3, c4 = st.columns([1, 3, 2, 3])
            c1.markdown(f"### {medals.get(rank, rank)}")
            c2.markdown(f"**{player['username']}**")
            c3.metric("Points", player["total_points"])
            c4.caption(
                f"✅ Correct winners: **{player['correct_winners']}**  \n"
                f"🎯 Exact scores: **{player['exact_scores']}**"
            )
