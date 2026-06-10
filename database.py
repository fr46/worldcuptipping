"""
database.py
-----------
Database layer using Supabase (PostgreSQL) with Streamlit caching.

Caching strategy:
  - get_all_matches() and get_all_users() are cached for 10 minutes.
  - Every write function calls _clear_cache() to invalidate immediately,
    so users always see fresh data after saving a prediction or result.
"""

import os
import hashlib
import streamlit as st
from supabase import create_client, Client


# ── Client ─────────────────────────────────────────────────────────────────────

def _get_client() -> Client:
    try:
        url = st.secrets["SUPABASE_URL"]
        key = st.secrets["SUPABASE_KEY"]
    except (KeyError, AttributeError, FileNotFoundError):
        url = os.environ.get("SUPABASE_URL", "")
        key = os.environ.get("SUPABASE_KEY", "")

    if not url or not key:
        st.error(
            "⚠️ Supabase credentials not found.\n\n"
            "Add SUPABASE_URL and SUPABASE_KEY to your `.streamlit/secrets.toml` "
            "or as environment variables."
        )
        st.stop()

    return create_client(url, key)


# ── Cache management ───────────────────────────────────────────────────────────

def _clear_cache():
    """
    Call this after any write operation so the next page load
    fetches fresh data instead of serving stale cached results.
    """
    get_all_matches.clear()
    get_all_users.clear()


# ── Init ───────────────────────────────────────────────────────────────────────

def init_db():
    _create_default_admin()


def _create_default_admin():
    sb = _get_client()
    result = sb.table("users").select("id").eq("is_admin", True).execute()
    if not result.data:
        sb.table("users").insert({
            "username": "admin",
            "password": hash_password("admin123"),
            "is_admin": True,
        }).execute()
        _clear_cache()


# ── Password ───────────────────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


# ── Users ──────────────────────────────────────────────────────────────────────

def register_user(username: str, password: str) -> tuple[bool, str]:
    if len(username) < 3:
        return False, "Username must be at least 3 characters."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    sb = _get_client()
    existing = sb.table("users").select("id").eq("username", username.strip()).execute()
    if existing.data:
        return False, "Username already taken. Please choose another."
    sb.table("users").insert({
        "username": username.strip(),
        "password": hash_password(password),
        "is_admin": False,
    }).execute()
    _clear_cache()
    return True, "ok"


def login_user(username: str, password: str):
    sb = _get_client()
    result = sb.table("users") \
               .select("*") \
               .eq("username", username.strip()) \
               .eq("password", hash_password(password)) \
               .execute()
    return result.data[0] if result.data else None


@st.cache_data(ttl=600, show_spinner=False)
def get_all_users():
    """Cached for 10 min. Cleared immediately on any user write."""
    sb = _get_client()
    result = sb.table("users") \
               .select("id, username, is_admin") \
               .order("is_admin", desc=True) \
               .order("username") \
               .execute()
    return result.data


# ── Matches ────────────────────────────────────────────────────────────────────

@st.cache_data(ttl=600, show_spinner=False)
def get_all_matches():
    """Cached for 10 min. Cleared immediately on any match write."""
    sb = _get_client()
    result = sb.table("matches").select("*").order("match_time").execute()
    return result.data


def get_match(match_id: int):
    """Not cached — used after writes where we need guaranteed fresh data."""
    sb = _get_client()
    result = sb.table("matches").select("*").eq("id", match_id).execute()
    return result.data[0] if result.data else None


def add_match(home_team, away_team, match_time, group_name, match_type="group"):
    sb = _get_client()
    sb.table("matches").insert({
        "home_team":  home_team,
        "away_team":  away_team,
        "match_time": match_time,
        "group_name": group_name,
        "match_type": match_type,
        "is_locked":  False,
    }).execute()
    _clear_cache()


def update_match(match_id: int, home_team: str, away_team: str,
                 match_time: str, group_name: str, match_type: str):
    sb = _get_client()
    sb.table("matches").update({
        "home_team":  home_team,
        "away_team":  away_team,
        "match_time": match_time,
        "group_name": group_name,
        "match_type": match_type,
    }).eq("id", match_id).execute()
    _clear_cache()


def delete_match(match_id: int):
    sb = _get_client()
    sb.table("predictions").delete().eq("match_id", match_id).execute()
    sb.table("matches").delete().eq("id", match_id).execute()
    _clear_cache()


def set_result(match_id: int, home_goals: int, away_goals: int,
               went_to_penalties: bool = False, penalty_winner: str | None = None):
    sb = _get_client()
    sb.table("matches").update({
        "home_goals":        home_goals,
        "away_goals":        away_goals,
        "went_to_penalties": went_to_penalties,
        "penalty_winner":    penalty_winner,
        "is_locked":         True,
    }).eq("id", match_id).execute()

    match      = get_match(match_id)
    match_type = match["match_type"]
    preds      = sb.table("predictions").select("*").eq("match_id", match_id).execute().data

    for pred in preds:
        if match_type == "knockout":
            points = calculate_knockout_points(
                pred["pred_home_goals"], pred["pred_away_goals"],
                bool(pred["pred_penalties"]), pred["pred_penalty_winner"],
                home_goals, away_goals,
                went_to_penalties, penalty_winner,
            )
        else:
            points = calculate_group_points(
                pred["pred_home_goals"], pred["pred_away_goals"],
                home_goals, away_goals,
            )
        sb.table("predictions").update({"points_earned": points}) \
          .eq("id", pred["id"]).execute()
    _clear_cache()


def clear_result(match_id: int):
    sb = _get_client()
    sb.table("matches").update({
        "home_goals":        None,
        "away_goals":        None,
        "went_to_penalties": None,
        "penalty_winner":    None,
        "is_locked":         False,
    }).eq("id", match_id).execute()
    sb.table("predictions").update({"points_earned": None}) \
      .eq("match_id", match_id).execute()
    _clear_cache()


def lock_match(match_id: int):
    sb = _get_client()
    sb.table("matches").update({"is_locked": True}).eq("id", match_id).execute()
    _clear_cache()


def unlock_match(match_id: int):
    sb = _get_client()
    sb.table("matches").update({"is_locked": False}).eq("id", match_id).execute()
    _clear_cache()


def get_match_dates() -> list[str]:
    """Derives from cached get_all_matches — no extra network call."""
    matches = get_all_matches()
    seen, dates = set(), []
    for m in matches:
        d = m["match_time"][:10]
        if d not in seen:
            seen.add(d)
            dates.append(d)
    return sorted(dates)


# ── Predictions ────────────────────────────────────────────────────────────────

def save_prediction(user_id: int, match_id: int,
                    home_goals: int, away_goals: int,
                    pred_penalties: bool = False,
                    pred_penalty_winner: str | None = None):
    sb = _get_client()
    existing = sb.table("predictions") \
                 .select("id") \
                 .eq("user_id", user_id) \
                 .eq("match_id", match_id) \
                 .execute()
    payload = {
        "user_id":             user_id,
        "match_id":            match_id,
        "pred_home_goals":     home_goals,
        "pred_away_goals":     away_goals,
        "pred_penalties":      pred_penalties,
        "pred_penalty_winner": pred_penalty_winner,
        "points_earned":       None,
    }
    if existing.data:
        sb.table("predictions").update(payload).eq("id", existing.data[0]["id"]).execute()
    else:
        sb.table("predictions").insert(payload).execute()
    # No _clear_cache() here — predictions don't affect match/user caches


def get_user_predictions(user_id: int):
    """
    Fetches this user's predictions fresh each time (small payload),
    then joins against the cached match list — so only 1 network call.
    """
    sb      = _get_client()
    preds   = sb.table("predictions").select("*").eq("user_id", user_id).execute().data
    matches = {m["id"]: m for m in get_all_matches()}   # cached
    result  = []
    for p in preds:
        m = matches.get(p["match_id"], {})
        result.append({
            **p,
            "home_team":             m.get("home_team"),
            "away_team":             m.get("away_team"),
            "match_time":            m.get("match_time"),
            "group_name":            m.get("group_name"),
            "match_type":            m.get("match_type", "group"),
            "actual_home":           m.get("home_goals"),
            "actual_away":           m.get("away_goals"),
            "actual_penalties":      m.get("went_to_penalties"),
            "actual_penalty_winner": m.get("penalty_winner"),
            "is_locked":             m.get("is_locked"),
        })
    result.sort(key=lambda r: r.get("match_time") or "")
    return result


def get_leaderboard():
    """
    2 network calls total: predictions (fresh) + users (cached).
    Aggregation happens in Python.
    """
    sb    = _get_client()
    users = [u for u in get_all_users() if not u["is_admin"]]   # cached
    preds = sb.table("predictions").select("user_id, points_earned").execute().data

    totals = {}
    for p in preds:
        uid = p["user_id"]
        pts = p["points_earned"] or 0
        if uid not in totals:
            totals[uid] = {"total_points": 0, "correct_winners": 0, "exact_scores": 0}
        totals[uid]["total_points"] += pts
        if pts >= 1:
            totals[uid]["correct_winners"] += 1
        if pts >= 3:
            totals[uid]["exact_scores"] += 1

    rows = []
    for user in users:
        uid = user["id"]
        agg = totals.get(uid, {"total_points": 0, "correct_winners": 0, "exact_scores": 0})
        rows.append({"username": user["username"], **agg})

    rows.sort(key=lambda r: (-r["total_points"], r["username"]))
    return rows


def get_match_predictions_summary(match_id: int):
    sb    = _get_client()
    preds = sb.table("predictions").select("*").eq("match_id", match_id).execute().data
    users = {u["id"]: u for u in get_all_users()}   # cached
    result = []
    for p in preds:
        u = users.get(p["user_id"], {})
        result.append({
            "username":            u.get("username", "?"),
            "pred_home_goals":     p["pred_home_goals"],
            "pred_away_goals":     p["pred_away_goals"],
            "pred_penalties":      p["pred_penalties"],
            "pred_penalty_winner": p["pred_penalty_winner"],
            "points_earned":       p["points_earned"],
        })
    result.sort(key=lambda r: r["username"])
    return result


def get_all_predictions_for_matches(match_ids: list[int]) -> dict[int, list]:
    if not match_ids:
        return {}
    sb    = _get_client()
    preds = sb.table("predictions") \
              .select("*") \
              .in_("match_id", match_ids) \
              .execute().data
    users = {u["id"]: u for u in get_all_users()}   # cached
    result: dict[int, list] = {}
    for p in preds:
        u   = users.get(p["user_id"], {})
        mid = p["match_id"]
        result.setdefault(mid, []).append({
            "username":            u.get("username", "?"),
            "pred_home_goals":     p["pred_home_goals"],
            "pred_away_goals":     p["pred_away_goals"],
            "pred_penalties":      p["pred_penalties"],
            "pred_penalty_winner": p["pred_penalty_winner"],
            "points_earned":       p["points_earned"],
            "match_id":            mid,
        })
    for mid in result:
        result[mid].sort(key=lambda r: r["username"])
    return result


# ── Database management ────────────────────────────────────────────────────────

def delete_user(user_id: int):
    sb = _get_client()
    sb.table("predictions").delete().eq("user_id", user_id).execute()
    sb.table("users").delete().eq("id", user_id).eq("is_admin", False).execute()
    _clear_cache()


def clear_all_results():
    sb = _get_client()
    sb.table("matches").update({
        "home_goals": None, "away_goals": None,
        "went_to_penalties": None, "penalty_winner": None, "is_locked": False,
    }).neq("id", 0).execute()
    sb.table("predictions").update({"points_earned": None}).neq("id", 0).execute()
    _clear_cache()


def clear_all_predictions():
    sb = _get_client()
    sb.table("predictions").delete().neq("id", 0).execute()
    _clear_cache()


def clear_all_matches():
    sb = _get_client()
    sb.table("predictions").delete().neq("id", 0).execute()
    sb.table("matches").delete().neq("id", 0).execute()
    _clear_cache()


def reset_database():
    sb = _get_client()
    sb.table("predictions").delete().neq("id", 0).execute()
    sb.table("matches").delete().neq("id", 0).execute()
    sb.table("users").delete().eq("is_admin", False).execute()
    _clear_cache()


def get_db_stats() -> dict:
    """Always fresh — used on the admin management page."""
    sb          = _get_client()
    players     = sb.table("users").select("id", count="exact").eq("is_admin", False).execute()
    matches     = sb.table("matches").select("id", count="exact").execute()
    results_in  = sb.table("matches").select("id", count="exact").not_.is_("home_goals", "null").execute()
    predictions = sb.table("predictions").select("id", count="exact").execute()
    return {
        "players":         players.count or 0,
        "matches":         matches.count or 0,
        "results_entered": results_in.count or 0,
        "predictions":     predictions.count or 0,
    }


def override_points(user_id: int, match_id: int, points: int):
    sb       = _get_client()
    existing = sb.table("predictions") \
                 .select("id") \
                 .eq("user_id", user_id) \
                 .eq("match_id", match_id) \
                 .execute()
    if existing.data:
        sb.table("predictions").update({"points_earned": points}) \
          .eq("id", existing.data[0]["id"]).execute()
    else:
        sb.table("predictions").insert({
            "user_id":             user_id,
            "match_id":            match_id,
            "pred_home_goals":     0,
            "pred_away_goals":     0,
            "pred_penalties":      False,
            "pred_penalty_winner": None,
            "points_earned":       points,
        }).execute()


def get_match_points_overview(match_id: int):
    sb    = _get_client()
    users = [u for u in get_all_users() if not u["is_admin"]]   # cached
    preds = {
        p["user_id"]: p
        for p in sb.table("predictions").select("*").eq("match_id", match_id).execute().data
    }
    result = []
    for user in users:
        uid  = user["id"]
        pred = preds.get(uid, {})
        result.append({
            "user_id":             uid,
            "username":            user["username"],
            "pred_home_goals":     pred.get("pred_home_goals"),
            "pred_away_goals":     pred.get("pred_away_goals"),
            "pred_penalties":      pred.get("pred_penalties", False),
            "pred_penalty_winner": pred.get("pred_penalty_winner"),
            "points_earned":       pred.get("points_earned"),
        })
    return result


# ── Scoring ────────────────────────────────────────────────────────────────────

def calculate_group_points(pred_home, pred_away, actual_home, actual_away) -> int:
    if pred_home == actual_home and pred_away == actual_away:
        return 3
    if _outcome(pred_home, pred_away) == _outcome(actual_home, actual_away):
        return 1
    return 0


def calculate_knockout_points(
    pred_home, pred_away,
    pred_penalties: bool, pred_penalty_winner: str | None,
    actual_home, actual_away,
    actual_penalties: bool, actual_penalty_winner: str | None,
) -> int:
    actual_winner = _knockout_winner(actual_home, actual_away, actual_penalties, actual_penalty_winner)
    pred_winner   = _knockout_winner(pred_home, pred_away, pred_penalties, pred_penalty_winner)
    if pred_winner != actual_winner:
        return 0
    base = 3 if (pred_home == actual_home and pred_away == actual_away) else 1
    pen  = 0
    if actual_penalties and pred_penalties:
        pen += 1
        if pred_penalty_winner == actual_penalty_winner:
            pen += 1
    return base + pen


def _knockout_winner(home_goals, away_goals, went_to_penalties, penalty_winner) -> str:
    if home_goals > away_goals:
        return "home"
    if away_goals > home_goals:
        return "away"
    if went_to_penalties and penalty_winner:
        return penalty_winner
    return "unknown"


def _outcome(home, away) -> str:
    if home > away:  return "home"
    if away > home:  return "away"
    return "draw"
