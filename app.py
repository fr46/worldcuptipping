"""
app.py  –  World Cup Tipping Game entry point.
Run with:  streamlit run app.py
"""

import streamlit as st
from database import init_db, login_user, register_user

st.set_page_config(
    page_title="⚽ World Cup Tipping",
    page_icon="⚽",
    layout="centered",
    initial_sidebar_state="expanded",
)

init_db()

if "user" not in st.session_state:
    st.session_state.user = None


def logout():
    st.session_state.user = None
    st.rerun()


def main():
    if st.session_state.user is None:
        show_auth_page()
    elif st.session_state.user["is_admin"]:
        show_admin_shell()
    else:
        show_player_shell()


# ── Auth ───────────────────────────────────────────────────────────────────────

def show_auth_page():
    st.title("⚽ World Cup Tipping Game")
    st.markdown("Predict match results and compete with friends!")
    st.divider()

    tab_login, tab_register = st.tabs(["🔑 Log in", "📝 Register"])

    with tab_login:
        st.subheader("Welcome back!")
        username = st.text_input("Username", key="login_user")
        password = st.text_input("Password", type="password", key="login_pass")
        if st.button("Log in", use_container_width=True, type="primary"):
            user = login_user(username, password)
            if user:
                st.session_state.user = user
                st.success(f"Welcome, {user['username']}! 🎉")
                st.rerun()
            else:
                st.error("Invalid username or password.")
        st.caption("**Admin account** → username: `admin`  password: `admin123`")

    with tab_register:
        st.subheader("Join the game")
        new_user  = st.text_input("Choose a username", key="reg_user")
        new_pass  = st.text_input("Choose a password (min 6 chars)", type="password", key="reg_pass")
        new_pass2 = st.text_input("Confirm password", type="password", key="reg_pass2")
        if st.button("Create account", use_container_width=True, type="primary"):
            if new_pass != new_pass2:
                st.error("Passwords don't match.")
            else:
                ok, msg = register_user(new_user, new_pass)
                if ok:
                    st.success("Account created! You can now log in. ✅")
                else:
                    st.error(msg)


# ── Player shell ───────────────────────────────────────────────────────────────

def show_player_shell():
    from pages import predictions, leaderboard, my_results, other_players

    with st.sidebar:
        st.title("⚽ Tipping Game")
        st.write(f"👤 **{st.session_state.user['username']}**")
        st.divider()
        page = st.radio(
            "Navigate",
            ["📋 Make Predictions", "👀 Other Players", "🏆 Leaderboard", "📊 My Results"],
            label_visibility="collapsed",
        )
        st.divider()
        if st.button("🚪 Log out", use_container_width=True):
            logout()

    if page == "📋 Make Predictions":
        predictions.show()
    elif page == "👀 Other Players":
        other_players.show()
    elif page == "🏆 Leaderboard":
        leaderboard.show()
    elif page == "📊 My Results":
        my_results.show()


# ── Admin shell ────────────────────────────────────────────────────────────────

def show_admin_shell():
    from pages import admin, db_management

    with st.sidebar:
        st.title("⚽ Admin Panel")
        st.write(f"🔧 **{st.session_state.user['username']}**")
        st.divider()
        page = st.radio(
            "Navigate",
            ["🏟️ Manage Matches", "📥 Enter Results", "🏆 Leaderboard", "⚙️ Database"],
            label_visibility="collapsed",
        )
        st.divider()
        if st.button("🚪 Log out", use_container_width=True):
            logout()

    if page == "⚙️ Database":
        db_management.show()
    else:
        admin.show(page)


main()
