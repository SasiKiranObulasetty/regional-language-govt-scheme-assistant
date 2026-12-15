"""Pytest fixtures with isolated temporary SQLite DB and clean sys.path injection."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app import create_app
from backend.config import Settings
from backend.services.corpus_loader import CorpusData, load_corpus
from backend.services.eligibility import EligibilityChecker
from backend.services.rag_engine import GroundedRAGEngine
from backend.services.retriever import HybridBilingualRetriever


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    """Isolated runtime settings pointing DB_PATH to pytest tmp_path."""
    return Settings(
        corpus_path=PROJECT_ROOT / "data" / "schemes_corpus.json",
        db_path=tmp_path / "test_assistant.db",
        frontend_dir=PROJECT_ROOT / "frontend",
        retrieval_min_score=0.18,
        top_k_citations=3,
    )


@pytest.fixture
def corpus(test_settings: Settings) -> CorpusData:
    return load_corpus(test_settings.corpus_path)


@pytest.fixture
def retriever(corpus: CorpusData) -> HybridBilingualRetriever:
    return HybridBilingualRetriever(corpus)


@pytest.fixture
def rag_engine(retriever: HybridBilingualRetriever, test_settings: Settings) -> GroundedRAGEngine:
    return GroundedRAGEngine(retriever, min_score=test_settings.retrieval_min_score)


@pytest.fixture
def eligibility_checker(corpus: CorpusData) -> EligibilityChecker:
    return EligibilityChecker(corpus)


@pytest.fixture
def client(test_settings: Settings) -> TestClient:
    app = create_app(settings=test_settings)
    with TestClient(app) as test_client:
        yield test_client
