from __future__ import annotations

import sqlite3

SCHEMA_VERSION = 2  # 2: TypingSessions.uncorrected_errors, DailyProgress.sessions

SCHEMA = """
CREATE TABLE IF NOT EXISTS Users(id INTEGER PRIMARY KEY, username TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS Lessons(id TEXT PRIMARY KEY, title TEXT, level INTEGER, language TEXT, difficulty INTEGER, content TEXT);
CREATE TABLE IF NOT EXISTS LessonProgress(id INTEGER PRIMARY KEY, lesson_id TEXT UNIQUE NOT NULL, completed INTEGER DEFAULT 0,
  best_wpm REAL DEFAULT 0, best_accuracy REAL DEFAULT 0, completed_at TEXT);
CREATE TABLE IF NOT EXISTS TypingSessions(id INTEGER PRIMARY KEY, session_type TEXT NOT NULL, language TEXT,
  wpm REAL,                  -- net speed: correct characters only
  raw_wpm REAL DEFAULT 0,    -- gross speed: every keystroke counted
  accuracy REAL,
  correct_characters INTEGER, incorrect_characters INTEGER,   -- keystrokes (errors stay counted after correction)
  total_characters INTEGER DEFAULT 0,                          -- all keystrokes typed
  uncorrected_errors INTEGER DEFAULT 0,                        -- wrong characters left in the finished text
  duration REAL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS DailyProgress(id INTEGER PRIMARY KEY, date TEXT UNIQUE NOT NULL, practice_duration REAL DEFAULT 0,
  completed_lessons INTEGER DEFAULT 0, total_characters INTEGER DEFAULT 0, error_count INTEGER DEFAULT 0,
  sessions INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS Settings(setting_key TEXT PRIMARY KEY, setting_value TEXT);
"""


class Database:
    """Thin SQLite wrapper. Every write is committed immediately (safe on crash)."""

    def __init__(self, path):
        self.conn = sqlite3.connect(str(path))
        try:
            self.conn.row_factory = sqlite3.Row
            self.conn.execute("PRAGMA journal_mode=WAL")
            self.conn.execute("PRAGMA synchronous=NORMAL")
            self.conn.executescript(SCHEMA)
            self._upgrade()  # databases made by earlier versions get the new columns
            self.conn.execute(
                f"PRAGMA user_version={SCHEMA_VERSION}"
            )  # lets future versions migrate safely
            self.conn.commit()
        except Exception:
            self.conn.close()  # do not keep a damaged file open
            raise

    # (table, column, definition) added after version 1; checked on every start, so the upgrade is idempotent
    _ADDED_COLUMNS = [
        ("TypingSessions", "uncorrected_errors", "INTEGER DEFAULT 0"),
        ("DailyProgress", "sessions", "INTEGER DEFAULT 0"),
    ]

    def _upgrade(self):
        for table, column, definition in self._ADDED_COLUMNS:
            have = {r["name"] for r in self.conn.execute(f"PRAGMA table_info({table})")}
            if column not in have:
                self.conn.execute(
                    f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
                )

    @property
    def schema_version(self) -> int:
        return self.conn.execute("PRAGMA user_version").fetchone()[0]

    def execute(self, sql, params=()):
        cur = self.conn.execute(sql, params)
        self.conn.commit()
        return cur

    def query(self, sql, params=()):
        return self.conn.execute(sql, params).fetchall()

    def close(self):
        self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False
