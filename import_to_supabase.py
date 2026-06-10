"""
import_to_supabase.py
---------------------
Run this ONCE after setting up Supabase and creating the tables.
It reads 'data/export.json' and uploads everything to your Supabase project.

Usage:
    python import_to_supabase.py

Make sure you have set SUPABASE_URL and SUPABASE_KEY in a .env file
or as environment variables before running.
"""

import json
import os

# Load .env if present
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from supabase import create_client

EXPORT_PATH = os.path.join(os.path.dirname(__file__), "data", "export.json")

SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")


def import_data():
    if not SUPABASE_URL or not SUPABASE_KEY:
        print("ERROR: SUPABASE_URL and SUPABASE_KEY must be set.")
        print("Create a .env file with those two values and try again.")
        return

    if not os.path.exists(EXPORT_PATH):
        print("ERROR: No export file found at", EXPORT_PATH)
        print("Run export_sqlite.py first.")
        return

    with open(EXPORT_PATH) as f:
        data = json.load(f)

    sb = create_client(SUPABASE_URL, SUPABASE_KEY)

    # ── Users ──────────────────────────────────────────────────────────────────
    users = data.get("users", [])
    if users:
        print(f"Importing {len(users)} users...")
        for user in users:
            try:
                sb.table("users").upsert(user).execute()
                print(f"  ✅ {user['username']}")
            except Exception as e:
                print(f"  ❌ {user['username']}: {e}")

    # ── Matches ────────────────────────────────────────────────────────────────
    matches = data.get("matches", [])
    if matches:
        print(f"\nImporting {len(matches)} matches...")
        for match in matches:
            # Fill in any missing columns added by migration
            match.setdefault("match_type", "group")
            match.setdefault("went_to_penalties", None)
            match.setdefault("penalty_winner", None)
            try:
                sb.table("matches").upsert(match).execute()
                print(f"  ✅ {match['home_team']} vs {match['away_team']}")
            except Exception as e:
                print(f"  ❌ {match['home_team']} vs {match['away_team']}: {e}")

    # ── Predictions ────────────────────────────────────────────────────────────
    predictions = data.get("predictions", [])
    if predictions:
        print(f"\nImporting {len(predictions)} predictions...")
        for pred in predictions:
            pred.setdefault("pred_penalties", False)
            pred.setdefault("pred_penalty_winner", None)
            try:
                sb.table("predictions").upsert(pred).execute()
            except Exception as e:
                print(f"  ❌ prediction id {pred.get('id')}: {e}")
        print(f"  ✅ {len(predictions)} predictions imported")

    print("\nImport complete! ✅")
    print("You can now delete data/export.json if you like.")


if __name__ == "__main__":
    import_data()
