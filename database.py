import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATABASE_PATH = DATA_DIR / "cloudpulse.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def init_db():
    DATA_DIR.mkdir(exist_ok=True)

    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS monitors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            url TEXT NOT NULL,
            interval INTEGER NOT NULL DEFAULT 60,
            timeout INTEGER NOT NULL DEFAULT 10,
            failure_threshold INTEGER NOT NULL DEFAULT 3,
            enabled INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS checks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            monitor_id INTEGER NOT NULL,
            timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            status_code INTEGER,
            response_time_ms REAL,
            success INTEGER NOT NULL,
            error_type TEXT,
            FOREIGN KEY (monitor_id) REFERENCES monitors(id)
        )
    """)

    existing_monitor = connection.execute(
        """
        SELECT id
        FROM monitors
        WHERE name = ?
        """,
        ("NBA Stats Analyzer",)
    ).fetchone()

    if existing_monitor is None:
        connection.execute(
            """
            INSERT INTO monitors (
                name,
                url,
                interval,
                timeout,
                failure_threshold,
                enabled
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                "NBA Stats Analyzer",
                "https://nba-stat-analyzers.onrender.com/health",
                600,
                10,
                3,
                1
            )
        )

    connection.commit()
    connection.close()