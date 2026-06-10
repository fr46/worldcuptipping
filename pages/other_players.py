"""
pages/other_players.py
----------------------
Shows what other players predicted for each match,
revealed only after the match is locked.

Handles both group-stage and knockout predictions,
showing penalty picks for knockout games.

View modes: 📅 Calendar | 🏟️ By Group | 📋 All Matches
"""

import streamlit as st
from datetime import datetime
from database import get_all_matches, get_match_dates, get_all_predictions_for_matches


def show():
    st.title("👀 Other Players' Predictions")
    st.markdown(
        "See what everyone predicted.  \n"
        "Your own predictions are highlighted."
    )
    st.divider()

    my_username    = st.session_state.user["username"]
    matches        = get_all_matches()

    if not matches:
        st.info("No matches scheduled yet.")
        return

    all_match_ids  = [m["id"] for m in matches]
    preds_by_match = get_all_predictions_for_matches(all_match_ids)

    view_mode = st.radio(
        "View by",
        ["📅 Calendar", "🏟️ By Group", "📋 All Matches"],
        horizontal=True,
        label_visibility="collapsed",
    )
    st.divider()

    if view_mode == "📅 Calendar":
        _calendar_view(matches, preds_by_match, my_username)
    elif view_mode == "🏟️ By Group":
        _group_view(matches, preds_by_match, my_username)
    else:
        _all_view(matches, preds_by_match, my_username)


# ── View modes ─────────────────────────────────────────────────────────────────

def _calendar_view(matches, preds_by_match, my_username):
    dates        = get_match_dates()
    today_str    = datetime.today().strftime("%Y-%m-%d")
    default_date = today_str if today_str in dates else (dates[0] if dates else None)
    if not default_date:
        return

    if "op_cal_date" not in st.session_state:
        st.session_state.op_cal_date = default_date

    st.markdown("#### 📅 Select a match day")

    months: dict[str, list[str]] = {}
    for d in dates:
        month_key = datetime.strptime(d, "%Y-%m-%d").strftime("%B %Y")
        months.setdefault(month_key, []).append(d)

    for month_label, month_dates in months.items():
        st.caption(f"**{month_label}**")
        rows = [month_dates[i:i+7] for i in range(0, len(month_dates), 7)]
        for row in rows:
            cols = st.columns(len(row))
            for col, date_str in zip(cols, row):
                dt          = datetime.strptime(date_str, "%Y-%m-%d")
                day_matches = [m for m in matches if m["match_time"].startswith(date_str)]
                locked_cnt  = sum(1 for m in day_matches if m["is_locked"])
                total       = len(day_matches)
                is_selected = (date_str == st.session_state.op_cal_date)
                pred_cnt    = sum(1 for m in day_matches if preds_by_match.get(m["id"]))
                badge       = f"{pred_cnt}/{total}"
                btn_label   = f"**{dt.day}**\n{dt.strftime('%a')}\n{badge}"
                with col:
                    if st.button(
                        btn_label, key=f"op_cal_{date_str}",
                        use_container_width=True,
                        type="primary" if is_selected else "secondary",
                    ):
                        st.session_state.op_cal_date = date_str
                        st.rerun()

    st.divider()

    selected    = st.session_state.op_cal_date
    dt_label    = datetime.strptime(selected, "%Y-%m-%d").strftime("%A, %d %B %Y")
    day_matches = [m for m in matches if m["match_time"].startswith(selected)]
    st.subheader(f"🗓️ {dt_label}")

    if not day_matches:
        st.info("No matches on this day.")
        return

    for match in day_matches:
        _match_predictions_card(match, preds_by_match, my_username)


def _group_view(matches, preds_by_match, my_username):
    groups: dict[str, list] = {}
    for m in matches:
        key = m["group_name"] or "Other"
        groups.setdefault(key, []).append(m)

    if not groups:
        st.info("No matches yet.")
        return

    for group_name, group_matches in groups.items():
        st.subheader(f"🏟️ {group_name}")
        for match in group_matches:
            _match_predictions_card(match, preds_by_match, my_username)
        st.divider()


def _all_view(matches, preds_by_match, my_username):
    for match in matches:
        _match_predictions_card(match, preds_by_match, my_username)


# ── Match predictions card ─────────────────────────────────────────────────────

def _match_predictions_card(match: dict, preds_by_match: dict, my_username: str):
    mid          = match["id"]
    predictions  = preds_by_match.get(mid, [])
    result_known = match["home_goals"] is not None
    is_knockout  = match["match_type"] == "knockout"

    with st.container(border=True):
        # Match header
        time_str = match["match_time"]
        try:
            time_str = datetime.strptime(time_str, "%Y-%m-%d %H:%M").strftime("%d %b  %H:%M")
        except ValueError:
            pass

        col_title, col_result = st.columns([4, 2])
        with col_title:
            ko_tag = "  🥊 Knockout" if is_knockout else ""
            st.markdown(f"### {match['home_team']} vs {match['away_team']}")
            st.caption(f"🕐 {time_str}  ·  {match.get('group_name') or ''}{ko_tag}")
        with col_result:
            if result_known:
                st.markdown(f"### ⚽ {match['home_goals']} – {match['away_goals']}")
                if is_knockout and match.get("went_to_penalties"):
                    pw      = match["penalty_winner"]
                    pw_name = match["home_team"] if pw == "home" else match["away_team"]
                    st.caption(f"🥅 Penalties → {pw_name} wins")
                else:
                    st.caption("Final result")
            else:
                st.caption("🔒 Locked — result pending")

        if not predictions:
            st.caption("_No predictions submitted for this match._")
            return

        st.divider()

        # Table header — extra columns for knockout
        if is_knockout:
            h1, h2, h3, h4, h5 = st.columns([3, 2, 2, 2, 2])
            h1.markdown("**Player**")
            h2.markdown(f"**{match['home_team']}**")
            h3.markdown(f"**{match['away_team']}**")
            h4.markdown("**Penalties**")
            h5.markdown("**Points**" if result_known else "")
        else:
            h1, h2, h3, h4 = st.columns([3, 2, 2, 2])
            h1.markdown("**Player**")
            h2.markdown(f"**{match['home_team']}**")
            h3.markdown(f"**{match['away_team']}**")
            h4.markdown("**Points**" if result_known else "")

        for pred in predictions:
            is_me = pred["username"] == my_username
            pts   = pred.get("points_earned")
            name  = f"**{pred['username']} ← you**" if is_me else pred["username"]

            if is_knockout:
                c1, c2, c3, c4, c5 = st.columns([3, 2, 2, 2, 2])
                c1.markdown(name)
                c2.markdown(f"**{pred['pred_home_goals']}**")
                c3.markdown(f"**{pred['pred_away_goals']}**")

                # Penalty prediction display
                if pred["pred_penalties"]:
                    pw      = pred["pred_penalty_winner"]
                    pw_name = match["home_team"] if pw == "home" else match["away_team"]
                    c4.caption(f"🥅 {pw_name}")
                else:
                    c4.caption("—")

                if result_known and pts is not None:
                    emoji = "🎯" if pts >= 3 else ("✅" if pts >= 1 else "❌")
                    c5.markdown(f"{emoji} **{pts}**")
                else:
                    c5.markdown("–")
            else:
                c1, c2, c3, c4 = st.columns([3, 2, 2, 2])
                c1.markdown(name)
                c2.markdown(f"**{pred['pred_home_goals']}**")
                c3.markdown(f"**{pred['pred_away_goals']}**")

                if result_known and pts is not None:
                    emoji = "🎯" if pts >= 3 else ("✅" if pts >= 1 else "❌")
                    c4.markdown(f"{emoji} **{pts}**")
                else:
                    c4.markdown("–")
