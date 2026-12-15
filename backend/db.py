"""SQLite persistence layer using parameterized queries."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Optional


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class DatabaseManager:
    """Thread-safe lightweight SQLite manager for audit logs and citizen feedback."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_db(self) -> None:
        """Create required SQLite tables idempotently."""
        with self.connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS query_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    query TEXT NOT NULL,
                    detected_language TEXT NOT NULL,
                    abstained INTEGER NOT NULL,
                    confidence REAL NOT NULL,
                    matched_scheme_ids TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS eligibility_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    age INTEGER NOT NULL,
                    annual_income_inr INTEGER NOT NULL,
                    occupation TEXT NOT NULL,
                    state TEXT NOT NULL,
                    gender TEXT NOT NULL,
                    landholding_acres REAL NOT NULL,
                    eligible_count INTEGER NOT NULL,
                    evaluated_count INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    query TEXT,
                    scheme_id TEXT,
                    rating INTEGER NOT NULL,
                    helpful INTEGER NOT NULL,
                    comment TEXT,
                    language TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def check_ready(self) -> bool:
        """Verify database connectivity."""
        try:
            with self.connect() as conn:
                conn.execute("SELECT 1").fetchone()
            return True
        except sqlite3.Error:
            return False

    def log_query(
        self,
        *,
        query: str,
        detected_language: str,
        abstained: bool,
        confidence: float,
        matched_scheme_ids: list[str],
    ) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO query_logs (
                    query, detected_language, abstained, confidence, matched_scheme_ids, created_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    query,
                    detected_language,
                    1 if abstained else 0,
                    float(confidence),
                    json.dumps(matched_scheme_ids),
                    _utc_now_iso(),
                ),
            )
            return int(cur.lastrowid)

    def log_eligibility(
        self,
        *,
        age: int,
        annual_income_inr: int,
        occupation: str,
        state: str,
        gender: str,
        landholding_acres: float,
        eligible_count: int,
        evaluated_count: int,
    ) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO eligibility_logs (
                    age, annual_income_inr, occupation, state, gender,
                    landholding_acres, eligible_count, evaluated_count, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    age,
                    annual_income_inr,
                    occupation,
                    state,
                    gender,
                    float(landholding_acres),
                    eligible_count,
                    evaluated_count,
                    _utc_now_iso(),
                ),
            )
            return int(cur.lastrowid)

    def add_feedback(
        self,
        *,
        query: Optional[str],
        scheme_id: Optional[str],
        rating: int,
        helpful: bool,
        comment: Optional[str],
        language: str,
    ) -> tuple[int, str]:
        created_at = _utc_now_iso()
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO feedback (
                    query, scheme_id, rating, helpful, comment, language, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    query,
                    scheme_id,
                    rating,
                    1 if helpful else 0,
                    comment,
                    language,
                    created_at,
                ),
            )
            return int(cur.lastrowid), created_at

    def list_recent_feedback(self, limit: int = 20) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, query, scheme_id, rating, helpful, comment, language, created_at
                FROM feedback
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [
                {
                    "id": row["id"],
                    "query": row["query"],
                    "scheme_id": row["scheme_id"],
                    "rating": row["rating"],
                    "helpful": bool(row["helpful"]),
                    "comment": row["comment"],
                    "language": row["language"],
                    "created_at": row["created_at"],
                }
                for row in rows
            ]
