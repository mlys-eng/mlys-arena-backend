# database.py - Connects to PostgreSQL when DATABASE_URL is set, otherwise uses local SQLite
import os
import sqlite3
import psycopg2
from psycopg2.extras import RealDictCursor


class _SQLiteCursorWrapper:
    # [ADAPTER] Translate PostgreSQL placeholders and RETURNING syntax for SQLite
    def __init__(self, cursor):
        self._cur = cursor

    def execute(self, query, params=None):
        sql = query.replace("%s", "?")
        if "RETURNING" in sql:
            sql = sql.split("RETURNING")[0].strip() + ";"
        if params is not None:
            self._cur.execute(sql, params)
        else:
            self._cur.execute(sql)

    def fetchone(self):
        row = self._cur.fetchone()
        return dict(row) if row else None

    def fetchall(self):
        return [dict(r) for r in self._cur.fetchall()]

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self._cur.close()


class _SQLiteConnWrapper:
    # [WRAPPER] Provide psycopg2-compatible methods backed by local arena.db
    def __init__(self, db_path="arena.db"):
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_tables()

    def _init_tables(self):
        cur = self._conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS tournament_config (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                subtitle TEXT NOT NULL,
                event_date TEXT NOT NULL,
                event_time TEXT NOT NULL,
                max_players INTEGER NOT NULL,
                prize_text TEXT NOT NULL,
                is_registration_open INTEGER NOT NULL DEFAULT 1
            );
            """
        )
        cur.execute(
            """
            INSERT OR IGNORE INTO tournament_config
            (id, title, subtitle, event_date, event_time, max_players, prize_text, is_registration_open)
            VALUES (1, 'MLYS DRAGON ARENA', 'STRATEGY • SKILL • GLORY', 'DEC 15, 2026', '7:00 PM (IST)', 64, 'Gold Pass & Champion Certificate', 1);
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS players (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_name TEXT NOT NULL,
                ign TEXT NOT NULL,
                player_tag TEXT UNIQUE NOT NULL,
                town_hall INTEGER NOT NULL,
                whatsapp TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'PENDING',
                points INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        self._conn.commit()
        cur.close()

    def cursor(self):
        return _SQLiteCursorWrapper(self._conn.cursor())

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()


class DatabaseConnection:
    # [INIT] Store optional database URL or read from environment
    def __init__(self, db_url: str | None = None):
        raw_url = db_url if db_url is not None else os.getenv("DATABASE_URL", "")
        self.db_url = raw_url.strip()

    # [CONNECT] Open PostgreSQL when URL exists, otherwise fall back to local SQLite
    def connect(self):
        if self.db_url:
            return psycopg2.connect(self.db_url, cursor_factory=RealDictCursor)
        return _SQLiteConnWrapper("arena.db")