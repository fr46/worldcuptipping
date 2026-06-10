"""
pages/db_management.py
----------------------
Admin-only page for managing the database:

  👥 Users      – view and delete player accounts
  🏟️ Matches    – edit details, override points per player, delete
  🧹 Bulk       – clear results, predictions, or full reset
"""

import streamlit as st
from database import (
    get_all_users, get_all_matches,
    delete_user, delete_match, update_match,
    clear_result, unlock_match,
    clear_all_results, clear_all_predictions,
    clear_all_matches, reset_database,
    get_db_stats,
    override_points, get_match_points_overview,
)


def show():
    st.title("⚙️ Database Management")
    st.markdown("Manage users, matches, and data. **All destructive actions require confirmation.**")
    st.divider()

    # ── Live stats bar ─────────────────────────────────────────────────────────
    stats = get_db_stats()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("👤 Players",     stats["players"])
    c2.metric("🏟️ Matches",     stats["matches"])
    c3.metric("📥 Results in",  stats["results_entered"])
    c4.metric("📋 Predictions", stats["predictions"])

    st.divider()

    tab_users, tab_matches, tab_bulk = st.tabs(["👥 Users", "🏟️ Matches", "🧹 Bulk Actions"])

    with tab_users:
        _manage_users()
    with tab_matches:
        _manage_matches()
    with tab_bulk:
        _bulk_actions()


# ── Users ──────────────────────────────────────────────────────────────────────

def _manage_users():
    st.subheader("👥 Manage Users")
    users   = get_all_users()
    players = [u for u in users if not u["is_admin"]]
    admins  = [u for u in users if u["is_admin"]]

    if not players:
        st.info("No player accounts yet.")
    else:
        st.markdown(f"**{len(players)} player(s) registered**")
        st.caption("Deleting a user also removes all their predictions.")

        for user in players:
            with st.container(border=True):
                col_name, col_btn = st.columns([4, 2])
                with col_name:
                    st.markdown(f"👤 **{user['username']}**")
                with col_btn:
                    arm_key = f"arm_user_{user['id']}"
                    if st.session_state.get(arm_key):
                        st.warning(f"Delete **{user['username']}** and all their predictions?")
                        cy, cn = st.columns(2)
                        with cy:
                            if st.button("✅ Yes, delete", key=f"confirm_user_{user['id']}",
                                         use_container_width=True, type="primary"):
                                delete_user(user["id"])
                                st.session_state.pop(arm_key, None)
                                st.success(f"Deleted {user['username']}.")
                                st.rerun()
                        with cn:
                            if st.button("❌ Cancel", key=f"cancel_user_{user['id']}",
                                         use_container_width=True):
                                st.session_state.pop(arm_key, None)
                                st.rerun()
                    else:
                        if st.button("🗑️ Delete", key=f"del_user_{user['id']}",
                                     use_container_width=True):
                            st.session_state[arm_key] = True
                            st.rerun()

    st.divider()
    st.caption(f"**Admin accounts ({len(admins)}):** " +
               ", ".join(a["username"] for a in admins) +
               "  ·  Admins cannot be deleted here.")


# ── Matches ────────────────────────────────────────────────────────────────────

def _manage_matches():
    st.subheader("🏟️ Manage Matches")
    matches = get_all_matches()

    if not matches:
        st.info("No matches in the database.")
        return

    st.caption("Expand a match to edit its details, manually adjust player points, or delete it.")

    for m in matches:
        is_knockout = m["match_type"] == "knockout"
        has_result  = m["home_goals"] is not None
        ko_tag      = "  🥊" if is_knockout else ""
        result_tag  = f"  ·  ✅ {m['home_goals']}–{m['away_goals']}" if has_result else ""
        lock_tag    = "  🔒" if m["is_locked"] else ""

        with st.expander(
            f"**{m['home_team']} vs {m['away_team']}**{ko_tag}{result_tag}{lock_tag}"
            f"  ·  {m['match_time']}  ·  {m['group_name'] or '—'}"
        ):
            edit_tab, points_tab, delete_tab = st.tabs(
                ["✏️ Edit details", "🎯 Override points", "🗑️ Delete"]
            )

            with edit_tab:
                _edit_match_tab(m)

            with points_tab:
                _override_points_tab(m)

            with delete_tab:
                _delete_match_tab(m)


def _edit_match_tab(m: dict):
    col1, col2 = st.columns(2)
    with col1:
        new_home = st.text_input("Home team",  value=m["home_team"],   key=f"e_home_{m['id']}")
        new_away = st.text_input("Away team",  value=m["away_team"],   key=f"e_away_{m['id']}")
        new_type = st.radio("Match type", ["group", "knockout"],
                            index=0 if m["match_type"] == "group" else 1,
                            horizontal=True, key=f"e_type_{m['id']}")
    with col2:
        new_group = st.text_input("Group / Round", value=m["group_name"] or "",
                                  key=f"e_group_{m['id']}")
        new_time  = st.text_input("Date & time (YYYY-MM-DD HH:MM)", value=m["match_time"],
                                  key=f"e_time_{m['id']}")

    btn_col, lock_col = st.columns(2)
    with btn_col:
        if st.button("💾 Save changes", key=f"save_edit_{m['id']}",
                     type="primary", use_container_width=True):
            update_match(m["id"], new_home, new_away, new_time, new_group, new_type)
            st.success("Match updated!")
            st.rerun()
    with lock_col:
        if m["is_locked"]:
            if st.button("🔓 Unlock match", key=f"unlock_{m['id']}",
                         use_container_width=True):
                unlock_match(m["id"])
                st.success("Match unlocked — predictions re-opened.")
                st.rerun()

    if m["home_goals"] is not None:
        st.divider()
        if st.button("🔄 Clear result & points", key=f"clear_res_{m['id']}",
                     use_container_width=True):
            clear_result(m["id"])
            st.success("Result cleared and points reset for this match.")
            st.rerun()


def _override_points_tab(m: dict):
    """
    Show every player's prediction and points for this match,
    with a number input to manually override each one.
    """
    st.markdown("**Manually set points for each player on this match.**")
    st.caption(
        "You can set any value — it completely replaces the calculated score. "
        "If a player has no prediction, a placeholder row is created so the "
        "points still count toward their leaderboard total."
    )

    players = get_match_points_overview(m["id"])

    if not players:
        st.info("No players registered yet.")
        return

    has_result = m["home_goals"] is not None

    # Show the actual result as context if available
    if has_result:
        result_str = f"**Actual result: {m['home_goals']} – {m['away_goals']}**"
        if m.get("went_to_penalties"):
            pw_name = m["home_team"] if m["penalty_winner"] == "home" else m["away_team"]
            result_str += f"  ·  Penalties: {pw_name} wins"
        st.info(result_str)
    else:
        st.warning("No result entered yet — you can still set points manually if needed.")

    st.divider()

    # Column headers
    h1, h2, h3, h4 = st.columns([3, 3, 2, 2])
    h1.markdown("**Player**")
    h2.markdown("**Their prediction**")
    h3.markdown("**Current pts**")
    h4.markdown("**Override to**")

    changed = {}   # user_id → new points value

    for player in players:
        uid      = player["user_id"]
        has_pred = player["pred_home_goals"] is not None
        cur_pts  = player["points_earned"]

        c1, c2, c3, c4 = st.columns([3, 3, 2, 2])

        with c1:
            st.markdown(f"**{player['username']}**")

        with c2:
            if has_pred:
                pred_str = f"{player['pred_home_goals']} – {player['pred_away_goals']}"
                if player["pred_penalties"]:
                    pw = player["pred_penalty_winner"]
                    pw_name = m["home_team"] if pw == "home" else m["away_team"]
                    pred_str += f"  ·  pens: {pw_name}"
                st.caption(pred_str)
            else:
                st.caption("_No prediction_")

        with c3:
            if cur_pts is not None:
                st.markdown(f"**{cur_pts}**")
            else:
                st.caption("–")

        with c4:
            new_val = st.number_input(
                "pts",
                min_value=0,
                max_value=20,
                value=int(cur_pts) if cur_pts is not None else 0,
                key=f"override_{m['id']}_{uid}",
                label_visibility="collapsed",
            )
            changed[uid] = new_val

    st.divider()

    if st.button("💾 Save all point overrides", key=f"save_overrides_{m['id']}",
                 type="primary", use_container_width=True):
        for uid, pts in changed.items():
            override_points(uid, m["id"], pts)
        st.success("Points updated! ✅")
        st.rerun()


def _delete_match_tab(m: dict):
    arm_key = f"arm_match_{m['id']}"
    st.warning(
        f"This will permanently delete **{m['home_team']} vs {m['away_team']}** "
        f"and **all predictions** for it."
    )
    if st.session_state.get(arm_key):
        col_yes, col_no = st.columns(2)
        with col_yes:
            if st.button("✅ Yes, delete match", key=f"confirm_match_{m['id']}",
                         type="primary", use_container_width=True):
                delete_match(m["id"])
                st.session_state.pop(arm_key, None)
                st.success("Match deleted.")
                st.rerun()
        with col_no:
            if st.button("❌ Cancel", key=f"cancel_match_{m['id']}",
                         use_container_width=True):
                st.session_state.pop(arm_key, None)
                st.rerun()
    else:
        if st.button("🗑️ Delete this match", key=f"del_match_{m['id']}",
                     use_container_width=True):
            st.session_state[arm_key] = True
            st.rerun()


# ── Bulk actions ───────────────────────────────────────────────────────────────

def _bulk_actions():
    st.subheader("🧹 Bulk Actions")
    st.error("⚠️ These actions affect large amounts of data and **cannot be undone**.")

    actions = [
        {
            "key":     "clear_results",
            "label":   "🔄 Clear all results & points",
            "desc":    "Removes every match result and resets all points to zero. "
                       "Matches and predictions are kept.",
            "fn":      clear_all_results,
            "success": "All results cleared. Points reset.",
        },
        {
            "key":     "clear_preds",
            "label":   "📋 Delete all predictions",
            "desc":    "Removes every player prediction. Users and matches are kept.",
            "fn":      clear_all_predictions,
            "success": "All predictions deleted.",
        },
        {
            "key":     "clear_matches",
            "label":   "🏟️ Delete all matches",
            "desc":    "Removes all matches and all predictions. Users are kept.",
            "fn":      clear_all_matches,
            "success": "All matches and predictions deleted.",
        },
        {
            "key":     "reset_db",
            "label":   "💣 Full reset",
            "desc":    "Deletes everything except the admin account. Start completely fresh.",
            "fn":      reset_database,
            "success": "Database reset. Only the admin account remains.",
        },
    ]

    for action in actions:
        with st.container(border=True):
            st.markdown(f"**{action['label']}**")
            st.caption(action["desc"])
            arm_key = f"arm_bulk_{action['key']}"
            if st.session_state.get(arm_key):
                col_yes, col_no = st.columns(2)
                with col_yes:
                    if st.button(f"✅ Confirm: {action['label']}",
                                 key=f"confirm_{action['key']}",
                                 type="primary", use_container_width=True):
                        action["fn"]()
                        st.session_state.pop(arm_key, None)
                        st.success(action["success"])
                        st.rerun()
                with col_no:
                    if st.button("❌ Cancel", key=f"cancel_{action['key']}",
                                 use_container_width=True):
                        st.session_state.pop(arm_key, None)
                        st.rerun()
            else:
                if st.button(action["label"], key=f"btn_{action['key']}",
                             use_container_width=True):
                    st.session_state[arm_key] = True
                    st.rerun()
