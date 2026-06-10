"""
export_sqlite.py
----------------
Run this ONCE on your local machine before switching to Supabase.
It reads your existing SQLite database and saves everything to
'data/export.json' so you can import it into Supabase afterwards.

Usage:
    python export_sqlite.py
"""

import sqlite3
import json
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "tipping.db")
OUT_PATH = os.path.join(os.path.dirname(__file__), "data", "export.json")


def export():
    if not os.path.exists(DB_PATH):
        print("No database found at", DB_PATH)
        print("Nothing to export.")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    data = {}
    for table in ["users", "matches", "predictions"]:
        try:
            rows = conn.execute(f"SELECT * FROM {table}").fetchall()
            data[table] = [dict(r) for r in rows]
            print(f"  {table}: {len(data[table])} rows exported")
        except Exception as e:
            print(f"  {table}: skipped ({e})")
            data[table] = []

    conn.close()

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w") as f:
        json.dump(data, f, indent=2)

    print(f"\nExport saved to: {OUT_PATH}")
    print("Keep this file safe — you'll need it for the import step.")


if __name__ == "__main__":
    export()
