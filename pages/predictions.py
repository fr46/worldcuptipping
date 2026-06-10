"""
pages/predictions.py
--------------------
Players enter score predictions here.

For knockout matches, extra inputs appear:
  • Checkbox: "Goes to penalties?"
  • If checked: radio to pick the penalty winner

View modes: 📅 Calendar | 🏟️ By Group | 📋 All Matches
"""

import streamlit as st
from datetime import datetime
from database import get_all_matches, get_user_predictions, save_prediction, get_match_dates


def show():
    st.title("📋 Make Your Predictions")
    st.markdown(
        "Enter your predicted score for each match. "
        "You can update predictions any time **before the match is locked**."
    )
    st.divider()

    user_id = st.session_state.user["id"]
    matches = get_all_matches()
    preds   = {p["match_id"]: p for p in get_user_predictions(user_id)}

    if not matches:
        st.info("No matches scheduled yet. Check back soon!")
        return

    view_mode = st.radio(
        "View by",
        ["📅 Calendar", "🏟️ By Group", "📋 All Matches"],
        horizontal=True,
        label_visibility="collapsed",
    )
    st.divider()

    if view_mode == "📅 Calendar":
        _calendar_view(matches, preds, user_id)
    elif view_mode == "🏟️ By Group":
        _group_view(matches, preds, user_id)
    else:
        _all_view(matches, preds, user_id)

    st.divider()
    st.info(
        "💡 **Group stage:** Exact score = 3 pts | Correct winner/draw = 1 pt  \n"
        "⚽ **Knockout:** Same score rules + up to 2 bonus pts for penalty prediction"
    )


# ── View modes ─────────────────────────────────────────────────────────────────

def _calendar_view(matches, preds, user_id):
    dates        = get_match_dates()
    today_str    = datetime.today().strftime("%Y-%m-%d")
    default_date = today_str if today_str in dates else (dates[0] if dates else None)

    if not default_date:
        st.info("No matches found.")
        return

    if "cal_selected_date" not in st.session_state:
        st.session_state.cal_selected_date = default_date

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
                dt            = datetime.strptime(date_str, "%Y-%m-%d")
                day_match_ids = {m["id"] for m in matches if m["match_time"].startswith(date_str)}
                done          = sum(1 for mid in day_match_ids if mid in preds)
                total         = len(day_match_ids)
                is_selected   = (date_str == st.session_state.cal_selected_date)
                all_done      = done == total and total > 0
                btn_label     = f"**{dt.day}**\n{dt.strftime('%a')}\n{'✅' if all_done else f'{done}/{total}'}"
                with col:
                    if st.button(
                        btn_label, key=f"cal_{date_str}",
                        use_container_width=True,
                        type="primary" if is_selected else "secondary",
                    ):
                        st.session_state.cal_selected_date = date_str
                        st.rerun()

    st.divider()

    selected    = st.session_state.cal_selected_date
    dt_label    = datetime.strptime(selected, "%Y-%m-%d").strftime("%A, %d %B %Y")
    day_matches = [m for m in matches if m["match_time"].startswith(selected)]
    st.subheader(f"🗓️ {dt_label}")

    if not day_matches:
        st.info("No matches on this day.")
        return

    for match in day_matches:
        _match_card(match, preds, user_id)


def _group_view(matches, preds, user_id):
    groups: dict[str, list] = {}
    for m in matches:
        key = m["group_name"] or "Other"
        groups.setdefault(key, []).append(m)
    for group_name, group_matches in groups.items():
        st.subheader(f"🏟️ {group_name}")
        for match in group_matches:
            _match_card(match, preds, user_id)
        st.divider()


def _all_view(matches, preds, user_id):
    for match in matches:
        _match_card(match, preds, user_id)


# ── Match card ─────────────────────────────────────────────────────────────────

def _match_card(match: dict, preds: dict, user_id: int):
    mid        = match["id"]
    locked     = bool(match["is_locked"])
    is_knockout = match["match_type"] == "knockout"
    existing   = preds.get(mid)

    default_home    = existing["pred_home_goals"]      if existing else 0
    default_away    = existing["pred_away_goals"]      if existing else 0
    default_pens    = bool(existing["pred_penalties"]) if existing else False
    default_pen_win = existing["pred_penalty_winner"]  if existing else None

    with st.container(border=True):
        # ── Header ────────────────────────────────────────────────────────────
        col_time, col_badge = st.columns([4, 1])
        with col_time:
            time_str = match["match_time"]
            try:
                time_str = datetime.strptime(time_str, "%Y-%m-%d %H:%M").strftime("%d %b  %H:%M")
            except ValueError:
                pass
            ko_badge = " 🥊 Knockout" if is_knockout else ""
            st.caption(f"🕐 {time_str}  ·  {match.get('group_name') or ''}{ko_badge}")
        with col_badge:
            if locked:
                st.caption("🔒 Locked")
            elif existing:
                st.caption("✅ Saved")
            else:
                st.caption("⏳ Open")

        # ── Score row ─────────────────────────────────────────────────────────
        col_home, col_score, col_away, col_btn = st.columns([3, 2, 3, 2])

        with col_home:
            st.markdown(f"**{match['home_team']}**")

        with col_score:
            sc1, sc2 = st.columns(2)
            with sc1:
                home_pred = st.number_input(
                    "H", min_value=0, max_value=20, value=default_home,
                    key=f"h_{mid}", disabled=locked, label_visibility="collapsed",
                )
            with sc2:
                away_pred = st.number_input(
                    "A", min_value=0, max_value=20, value=default_away,
                    key=f"a_{mid}", disabled=locked, label_visibility="collapsed",
                )

        with col_away:
            st.markdown(f"**{match['away_team']}**")

        with col_btn:
            if locked and match["home_goals"] is not None:
                st.markdown(f"**{match['home_goals']} – {match['away_goals']}**")
                if match.get("went_to_penalties"):
                    st.caption(f"🎯 Pens: {match['penalty_winner']} wins")
                if existing and existing.get("points_earned") is not None:
                    pts   = existing["points_earned"]
                    emoji = "🎯" if pts >= 3 else ("✅" if pts == 1 else "❌")
                    st.caption(f"{emoji} {pts} pts")

        # ── Knockout extra inputs ─────────────────────────────────────────────
        pred_pens    = False
        pred_pen_win = None

        if is_knockout and not locked:
            st.markdown("---")
            pred_pens = st.checkbox(
                "🥅 Predict it goes to penalties?",
                value=default_pens,
                key=f"pens_{mid}",
                disabled=locked,
            )
            if pred_pens:
                pen_options = [match["home_team"], match["away_team"]]
                pen_index   = 0
                if default_pen_win == "away":
                    pen_index = 1
                pen_choice = st.radio(
                    "Who wins the shootout?",
                    pen_options,
                    index=pen_index,
                    key=f"pen_win_{mid}",
                    horizontal=True,
                    disabled=locked,
                )
                pred_pen_win = "home" if pen_choice == match["home_team"] else "away"

        elif is_knockout and locked:
            # Show what the player predicted for knockout extras
            if existing and existing.get("pred_penalties"):
                pw = existing.get("pred_penalty_winner")
                pw_name = match["home_team"] if pw == "home" else match["away_team"]
                st.caption(f"Your penalty prediction: {pw_name} wins shootout")

        # ── Save button ───────────────────────────────────────────────────────
        if not locked:
            if st.button("💾 Save", key=f"save_{mid}", use_container_width=True):
                save_prediction(
                    user_id, mid, home_pred, away_pred,
                    pred_penalties=pred_pens,
                    pred_penalty_winner=pred_pen_win,
                )
                st.success("Saved! ✅")
                st.rerun()
