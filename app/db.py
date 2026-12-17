import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
  player_id          INTEGER PRIMARY KEY,
  tables_mode        TEXT    NOT NULL DEFAULT 'recommended'
                     CHECK (tables_mode IN ('recommended', 'all', 'manual')),
  tables_manual      TEXT    NOT NULL DEFAULT '[2,3,6,7]',
  questions_per_game INTEGER NOT NULL DEFAULT 12
);
CREATE TABLE IF NOT EXISTS sessions (
  id          INTEGER PRIMARY KEY,
  player_id   INTEGER NOT NULL,
  game        TEXT    NOT NULL,
  status      TEXT    NOT NULL CHECK (status IN ('active', 'completed', 'discarded')),
  tables      TEXT    NOT NULL,
  n_questions INTEGER NOT NULL,
  started_at  TEXT    NOT NULL,
  ended_at    TEXT,
  active_ms   INTEGER
);
CREATE TABLE IF NOT EXISTS attempts (
  id         INTEGER PRIMARY KEY,
  session_id INTEGER NOT NULL REFERENCES sessions(id),
  player_id  INTEGER NOT NULL,
  game       TEXT    NOT NULL,
  created_at TEXT    NOT NULL,
  fact_a     INTEGER NOT NULL,
  fact_b     INTEGER NOT NULL,
  shown_a    INTEGER NOT NULL,
  shown_b    INTEGER NOT NULL,
  answer     INTEGER,             -- NULL = tiempo agotado
  correct    INTEGER NOT NULL,
  time_ms    INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS attempts_session ON attempts(session_id);
-- Caché derivada de attempts (ver Store.rebuild_fact_state)
CREATE TABLE IF NOT EXISTS fact_state (
  player_id   INTEGER NOT NULL,
  fact_a      INTEGER NOT NULL,
  fact_b      INTEGER NOT NULL,
  box         INTEGER NOT NULL,
  next_review TEXT    NOT NULL,
  PRIMARY KEY (player_id, fact_a, fact_b)
);
"""


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init(path: Path) -> None:
    with connect(path) as conn:
        conn.executescript(SCHEMA)
    conn.close()
