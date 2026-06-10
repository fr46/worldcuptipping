# ⚽ World Cup Tipping Game

A browser-based tipping game built with Python + Streamlit.
Players predict match scores and earn points. An admin enters real results.

---

## 📁 Project structure

```
worldcup_tipping/
├── app.py              ← entry point, run this
├── database.py         ← all database logic (SQLite)
├── requirements.txt    ← Python packages needed
├── data/               ← created automatically (holds tipping.db)
└── pages/
    ├── predictions.py  ← player: enter predictions
    ├── my_results.py   ← player: see your scores
    ├── leaderboard.py  ← everyone: see rankings
    └── admin.py        ← admin: manage matches & results
```

---

## 🚀 Quick start (local)

### 1. Install Python 3.10+
Download from https://python.org if you don't have it.

### 2. Install dependencies
Open a terminal in this folder and run:
```bash
pip install -r requirements.txt
```

### 3. Run the app
```bash
streamlit run app.py
```
Your browser will open automatically at http://localhost:8501

---

## 👤 Default accounts

| Role  | Username | Password  |
|-------|----------|-----------|
| Admin | admin    | admin123  |

Players register themselves on the login page.
**Change the admin password** after first login (or in database.py before first run).

---

## 🌐 Deploy online (free) — share with friends

### Option A: Streamlit Community Cloud (easiest)
1. Push this folder to a GitHub repository (free at github.com)
2. Go to https://share.streamlit.io
3. Click "New app" → connect your GitHub repo → set main file to `app.py`
4. Click Deploy → you get a public URL like `https://yourname-tipping.streamlit.app`

### Option B: Railway.app
1. Push to GitHub
2. Go to https://railway.app → New Project → Deploy from GitHub
3. Add environment variable: `PORT=8501`
4. Done — public URL provided automatically

> ⚠️ **Note on the database:** SQLite stores data in a local file (`data/tipping.db`).
> On Streamlit Community Cloud this file resets when the app restarts.
> For a persistent hosted app, consider upgrading to Supabase (free tier) — ask Claude to help you migrate!

---

## 🎯 Scoring rules

| Prediction | Points |
|------------|--------|
| Exact correct score | 3 pts |
| Correct winner or draw (wrong score) | 1 pt |
| Wrong winner | 0 pts |

---

## 💡 Ideas for extending the app

- Add a deadline: auto-lock matches at kick-off time using `datetime`
- Send email reminders before matches using `smtplib`
- Add a "joker" feature: double points on one chosen match
- Support knockout stage (extra time / penalties)
- Export leaderboard to Excel with `openpyxl`
- Swap SQLite for Supabase for persistent cloud storage
