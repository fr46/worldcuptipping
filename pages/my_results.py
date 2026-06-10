"""
pages/my_results.py
--------------------
Shows a player a detailed breakdown of all their predictions,
actual results, and points earned per match.

Handles both group-stage and knockout matches, showing
penalty predictions and outcomes for knockout games.
"""

import streamlit as st
from database import get_user_predictions


def show():
    st.title("📊 My Results")
    st.markdown("A full breakdown of your predictions and points earned.")
    st.divider()

    user_id = st.session_state.user["id"]
    preds   = get_user_predictions(user_id)

    if not preds:
        st.info("You haven't made any predictions yet. Head to **Make Predictions** to get started!")
        return

    # ── Summary stats ──────────────────────────────────────────────────────────
    total_pts    = sum(p["points_earned"] or 0 for p in preds)
    exact_scores = sum(1 for p in preds if (p["points_earned"] or 0) >= 3)
    correct_wins = sum(1 for p in preds if (p["points_earned"] or 0) >= 1)
    predicted    = len(preds)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Points",      total_pts)
    c2.metric("Exact Scores 🎯",   exact_scores)
    c3.metric("Correct Winner ✅",  correct_wins)
    c4.metric("Predictions Made",  predicted)

    st.divider()

    # ── Per-match breakdown ────────────────────────────────────────────────────
    for p in preds:
        result_known = p["actual_home"] is not None
        pts          = p["points_earned"]
        is_knockout  = p["match_type"] == "knockout"

        if not result_known:
            status_emoji = "⏳"
            status_text  = "Awaiting result"
        elif pts == 0:
            status_emoji = "❌"
            status_text  = "Wrong prediction — 0 pts"
        elif pts == 1:
            status_emoji = "✅"
            status_text  = "Correct winner! +1 pt"
        elif pts == 2:
            status_emoji = "✅"
            status_text  = "Correct winner + penalty bonus! +2 pts"
        elif pts == 3:
            status_emoji = "🎯"
            status_text  = "Exact score! +3 pts"
        elif pts == 4:
            status_emoji = "🎯"
            status_text  = "Exact score + penalty bonus! +4 pts"
        else:
            status_emoji = "🏆"
            status_text  = f"Perfect knockout prediction! +{pts} pts"

        with st.container(border=True):
            # Match title + status
            st.caption(
                f"🕐 {p['match_time']}  ·  {p['group_name'] or ''}"
                + ("  🥊 Knockout" if is_knockout else "")
            )
            st.markdown(f"**{p['home_team']} vs {p['away_team']}**  —  {status_emoji} {status_text}")

            # Main score row
            col_pred, col_result, col_pts = st.columns([3, 3, 2])

            with col_pred:
                st.markdown("**Your prediction**")
                st.markdown(f"### {p['pred_home_goals']} – {p['pred_away_goals']}")
                # Show penalty prediction for knockout
                if is_knockout:
                    if p["pred_penalties"]:
                        pw      = p["pred_penalty_winner"]
                        pw_name = p["home_team"] if pw == "home" else p["away_team"]
                        st.caption(f"🥅 Predicted penalties → {pw_name} wins")
                    else:
                        st.caption("🥅 No penalties predicted")

            with col_result:
                st.markdown("**Actual result**")
                if result_known:
                    st.markdown(f"### {p['actual_home']} – {p['actual_away']}")
                    if is_knockout:
                        if p["actual_penalties"]:
                            apw      = p["actual_penalty_winner"]
                            apw_name = p["home_team"] if apw == "home" else p["away_team"]
                            st.caption(f"🥅 Went to penalties → {apw_name} wins")
                        else:
                            st.caption("🥅 No penalties")
                else:
                    st.markdown("### –")

            with col_pts:
                st.markdown("**Points**")
                if result_known and pts is not None:
                    st.markdown(f"### {pts}")
                    # Break down the points for knockout matches
                    if is_knockout and pts is not None:
                        _show_knockout_breakdown(p)
                else:
                    st.markdown("### –")


def _show_knockout_breakdown(p: dict):
    """Show a small points breakdown for knockout matches."""
    actual_home     = p["actual_home"]
    actual_away     = p["actual_away"]
    pred_home       = p["pred_home_goals"]
    pred_away       = p["pred_away_goals"]
    actual_pens     = bool(p["actual_penalties"])
    actual_pen_win  = p["actual_penalty_winner"]
    pred_pens       = bool(p["pred_penalties"])
    pred_pen_win    = p["pred_penalty_winner"]

    # Determine actual advancing team
    if actual_home > actual_away:
        actual_winner = "home"
    elif actual_away > actual_home:
        actual_winner = "away"
    else:
        actual_winner = actual_pen_win  # level → penalty winner advances

    # Determine predicted advancing team
    if pred_home > pred_away:
        pred_winner = "home"
    elif pred_away > pred_home:
        pred_winner = "away"
    else:
        pred_winner = pred_pen_win

    lines = []
    if pred_winner == actual_winner:
        if pred_home == actual_home and pred_away == actual_away:
            lines.append("🎯 Exact score: +3")
        else:
            lines.append("✅ Correct winner: +1")
        if actual_pens and pred_pens:
            lines.append("🥅 Predicted penalties: +1")
            if pred_pen_win == actual_pen_win:
                lines.append("🔫 Correct shootout winner: +1")

    if lines:
        st.caption("  \n".join(lines))
