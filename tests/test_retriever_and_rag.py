"""Tests for hybrid bilingual retrieval, Telugu script support, and abstention guard."""

from __future__ import annotations

import pytest

from backend.services.corpus_loader import CorpusData
from backend.services.rag_engine import GroundedRAGEngine


def test_corpus_has_ten_verified_bilingual_schemes(corpus: CorpusData) -> None:
    assert len(corpus.schemes) == 10
    categories = {s.category for s in corpus.schemes}
    assert {"farmer_support", "scholarship", "healthcare", "housing", "msme_loan", "pension"} <= categories
    for scheme in corpus.schemes:
        assert scheme.name_en and scheme.name_te
        assert scheme.official_portal.startswith("http")
        assert len(scheme.sections) >= 1
        assert len(scheme.transliteration_tags) >= 2


@pytest.mark.parametrize(
    ("query", "expected_scheme_id"),
    [
        ("What is the landholding limit for Rythu Bharosa farmer investment support?", "rythu-bharosa-pm-kisan"),
        ("Who is eligible for Vidya Deevena post-matric tuition fee reimbursement?", "vidya-deevena-scholarship"),
        ("How much cashless hospitalization coverage does Aarogyasri provide?", "aarogyasri-health-assurance"),
        ("What are Shishu, Kishore, and Tarun loan tiers in PM MUDRA Yojana?", "pm-mudra-msme-loan"),
        ("What is the age limit and monthly amount for NTR Bharosa old age pension?", "ntr-bharosa-aasara-pension"),
        ("What is the subsidy for setting up a new manufacturing enterprise under PMEGP?", "pmegp-msme-subsidy"),
        ("Who gets the Indiramma Indlu PMAY affordable housing grant?", "pmay-indirammaindlu-housing"),
    ],
)
def test_english_retrieval_accuracy(
    rag_engine: GroundedRAGEngine, query: str, expected_scheme_id: str
) -> None:
    res = rag_engine.answer(query, language="en", top_k=3)
    assert res.abstained is False
    assert res.detected_language == "en"
    assert res.confidence >= 0.18
    assert len(res.citations) >= 1
    assert res.matched_scheme_ids[0] == expected_scheme_id
    assert res.citations[0].scheme_id == expected_scheme_id
    assert res.citations[0].official_portal.startswith("http")


@pytest.mark.parametrize(
    ("telugu_query", "expected_scheme_id"),
    [
        ("రైతు భరోసా పథకం భూమి పరిమితి మరియు ఆర్థిక సహాయం ఎంత?", "rythu-bharosa-pm-kisan"),
        ("ఆరోగ్యశ్రీ నగదు రహిత వైద్యం ఆదాయ పరిమితి ఏమిటి?", "aarogyasri-health-assurance"),
        ("విద్యా దీవెన స్కాలర్‌షిప్ ఫీజు రీయింబర్స్‌మెంట్ అర్హత వివరాలు", "vidya-deevena-scholarship"),
        ("వృద్ధాప్య పింఛను ఎన్టీఆర్ భరోసా వయస్సు మరియు ఆదాయం ఎంత?", "ntr-bharosa-aasara-pension"),
        ("ముద్రా యోజన సూక్ష్మ వ్యాపార రుణం వివరాలు చెప్పండి", "pm-mudra-msme-loan"),
    ],
)
def test_telugu_unicode_script_retrieval(
    rag_engine: GroundedRAGEngine, telugu_query: str, expected_scheme_id: str
) -> None:
    res = rag_engine.answer(telugu_query, language="auto", top_k=3)
    assert res.abstained is False
    assert res.detected_language == "te"
    assert res.response_language == "bilingual"
    assert expected_scheme_id in res.matched_scheme_ids
    assert res.citations[0].scheme_id == expected_scheme_id
    assert res.answer_te and res.answer_en


@pytest.mark.parametrize(
    ("translit_query", "expected_scheme_id"),
    [
        ("rythu bharosa panta sahayam eligibility", "rythu-bharosa-pm-kisan"),
        ("aarogyasri vaidyam hospital cashless card", "aarogyasri-health-assurance"),
        ("talliki vandanam badi school attendance rule", "amma-vodi-talliki-vandanam"),
    ],
)
def test_telugu_transliteration_retrieval(
    rag_engine: GroundedRAGEngine, translit_query: str, expected_scheme_id: str
) -> None:
    res = rag_engine.answer(translit_query, language="auto", top_k=3)
    assert res.abstained is False
    assert res.detected_language == "te_translit"
    assert res.matched_scheme_ids[0] == expected_scheme_id


@pytest.mark.parametrize(
    "out_of_scope_query",
    [
        "What is the weather forecast for Tokyo tomorrow?",
        "How do I bake a chocolate truffle cake at home?",
        "Write a Python binary search sorting function",
        "Who won the FIFA World Cup golden boot in 2022?",
        "టోక్యో నగరంలో రేపు వాతావరణం ఎలా ఉంటుంది?",
    ],
)
def test_strict_no_hallucination_abstention_guard(
    rag_engine: GroundedRAGEngine, out_of_scope_query: str
) -> None:
    res = rag_engine.answer(out_of_scope_query, language="auto", top_k=3)
    assert res.abstained is True
    assert res.citations == []
    assert res.matched_scheme_ids == []
    assert res.abstention_reason is not None
    assert "threshold" in res.abstention_reason.lower()
