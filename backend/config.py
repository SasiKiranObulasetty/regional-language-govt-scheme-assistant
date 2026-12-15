"""Application configuration loaded from environment variables with safe defaults."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


@dataclass
class Settings:
    """Runtime settings for corpus, SQLite storage, and retrieval thresholds."""

    app_name: str = "Regional Language Govt Scheme Assistant"
    app_version: str = "1.0.0"
    corpus_path: Path = Path(
        os.getenv("CORPUS_PATH", str(BASE_DIR / "data" / "schemes_corpus.json"))
    )
    db_path: Path = Path(
        os.getenv("DB_PATH", str(BASE_DIR / "data" / "assistant.db"))
    )
    frontend_dir: Path = Path(
        os.getenv("FRONTEND_DIR", str(BASE_DIR / "frontend"))
    )
    retrieval_min_score: float = float(os.getenv("RETRIEVAL_MIN_SCORE", "0.18"))
    top_k_citations: int = int(os.getenv("TOP_K_CITATIONS", "3"))


def get_settings() -> Settings:
    """Return current settings evaluated from environment variables."""
    return Settings(
        corpus_path=Path(
            os.getenv("CORPUS_PATH", str(BASE_DIR / "data" / "schemes_corpus.json"))
        ),
        db_path=Path(
            os.getenv("DB_PATH", str(BASE_DIR / "data" / "assistant.db"))
        ),
        frontend_dir=Path(
            os.getenv("FRONTEND_DIR", str(BASE_DIR / "frontend"))
        ),
        retrieval_min_score=float(os.getenv("RETRIEVAL_MIN_SCORE", "0.18")),
        top_k_citations=int(os.getenv("TOP_K_CITATIONS", "3")),
    )
