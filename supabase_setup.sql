-- supabase_setup.sql
-- Run this once in the Supabase SQL Editor to create all tables.
-- Go to: your project → SQL Editor → New query → paste this → Run

-- ── Users ──────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id         BIGSERIAL PRIMARY KEY,
    username   TEXT      UNIQUE NOT NULL,
    password   TEXT      NOT NULL,
    is_admin   BOOLEAN   NOT NULL DEFAULT false
);

-- ── Matches ────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS matches (
    id                  BIGSERIAL PRIMARY KEY,
    home_team           TEXT      NOT NULL,
    away_team           TEXT      NOT NULL,
    match_time          TEXT      NOT NULL,
    group_name          TEXT,
    match_type          TEXT      NOT NULL DEFAULT 'group',
    home_goals          INTEGER   DEFAULT NULL,
    away_goals          INTEGER   DEFAULT NULL,
    went_to_penalties   BOOLEAN   DEFAULT NULL,
    penalty_winner      TEXT      DEFAULT NULL,
    is_locked           BOOLEAN   NOT NULL DEFAULT false
);

-- ── Predictions ────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS predictions (
    id                   BIGSERIAL PRIMARY KEY,
    user_id              BIGINT    NOT NULL REFERENCES users(id)   ON DELETE CASCADE,
    match_id             BIGINT    NOT NULL REFERENCES matches(id) ON DELETE CASCADE,
    pred_home_goals      INTEGER   NOT NULL DEFAULT 0,
    pred_away_goals      INTEGER   NOT NULL DEFAULT 0,
    pred_penalties       BOOLEAN   NOT NULL DEFAULT false,
    pred_penalty_winner  TEXT      DEFAULT NULL,
    points_earned        INTEGER   DEFAULT NULL,
    UNIQUE(user_id, match_id)
);

-- ── Row Level Security ─────────────────────────────────────────────────────────
-- Disable RLS so the app can read/write freely using the anon key.
-- This is fine because all access is controlled by the app itself.
ALTER TABLE users       DISABLE ROW LEVEL SECURITY;
ALTER TABLE matches     DISABLE ROW LEVEL SECURITY;
ALTER TABLE predictions DISABLE ROW LEVEL SECURITY;
