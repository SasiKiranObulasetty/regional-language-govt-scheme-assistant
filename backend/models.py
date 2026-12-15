"""Pydantic v2 request and response schemas with strict validation."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

LanguagePref = Literal["auto", "en", "te", "bilingual"]
GenderType = Literal["male", "female", "other"]
OccupationType = Literal[
    "farmer",
    "tenant_farmer",
    "agricultural_worker",
    "student",
    "entrepreneur",
    "self_employed",
    "artisan",
    "shopkeeper",
    "msme_owner",
    "unemployed_youth",
    "unemployed",
    "senior_citizen",
    "retired",
    "worker",
    "homemaker",
    "salaried_govt",
    "salaried_private",
]


class AskRequest(BaseModel):
    """Query payload for the bilingual RAG endpoint."""

    query: str = Field(..., min_length=2, max_length=600, description="Citizen question in English, Telugu script, or Romanized Telugu")
    language: LanguagePref = Field(default="auto", description="Preferred output language")
    top_k: int = Field(default=3, ge=1, le=5, description="Maximum number of verified citations to return")

    @field_validator("query")
    @classmethod
    def strip_and_validate_query(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Query must contain at least 2 non-whitespace characters.")
        return cleaned


class Citation(BaseModel):
    """Grounded policy citation linking an answer claim to a verified corpus section."""

    scheme_id: str
    scheme_name_en: str
    scheme_name_te: str
    section_id: str
    section_title_en: str
    section_title_te: str
    official_portal: str
    helpline: str
    quote_en: str
    quote_te: str
    score: float


class AskResponse(BaseModel):
    """Structured grounded response or strict no-hallucination abstention."""

    query: str
    detected_language: Literal["en", "te", "te_translit"]
    response_language: Literal["en", "te", "bilingual"]
    abstained: bool
    confidence: float
    answer_en: str
    answer_te: str
    citations: list[Citation]
    matched_scheme_ids: list[str]
    abstention_reason: Optional[str] = None


class EligibilityRequest(BaseModel):
    """Citizen profile payload for deterministic rule-based eligibility checking."""

    age: int = Field(..., ge=0, le=120)
    annual_income_inr: int = Field(..., ge=0, le=100_000_000)
    occupation: OccupationType
    state: str = Field(..., min_length=2, max_length=60)
    gender: GenderType
    landholding_acres: float = Field(default=0.0, ge=0.0, le=1000.0)
    is_student: Optional[bool] = None
    scheme_id: Optional[str] = Field(default=None, description="Optional specific scheme_id to evaluate")
    language: LanguagePref = Field(default="bilingual")

    @field_validator("state")
    @classmethod
    def normalize_state(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("State cannot be empty.")
        return cleaned


class RuleCriterionResult(BaseModel):
    """Evaluation outcome for a single deterministic eligibility criterion."""

    criterion: str
    passed: bool
    expected: str
    actual: str
    message_en: str
    message_te: str


class SchemeEligibilityResult(BaseModel):
    """Eligibility evaluation result for one scheme."""

    scheme_id: str
    scheme_name_en: str
    scheme_name_te: str
    category: str
    jurisdiction: str
    verdict: Literal["eligible", "not_eligible"]
    eligible: bool
    matched_criteria: list[RuleCriterionResult]
    unmet_criteria: list[RuleCriterionResult]
    benefits_en: str
    benefits_te: str
    rule_section_ref: str
    official_portal: str


class EligibilityResponse(BaseModel):
    """Full eligibility check output across one or all schemes."""

    evaluated_count: int
    eligible_count: int
    results: list[SchemeEligibilityResult]


class SchemeSectionOut(BaseModel):
    """Section detail inside a scheme record."""

    section_id: str
    section_title_en: str
    section_title_te: str
    content_en: str
    content_te: str


class SchemeSummaryOut(BaseModel):
    """Scheme metadata returned by /api/schemes."""

    scheme_id: str
    category: str
    jurisdiction: str
    name_en: str
    name_te: str
    summary_en: str
    summary_te: str
    benefits_en: str
    benefits_te: str
    official_portal: str
    helpline: str
    transliteration_tags: list[str]
    eligibility_rules: dict
    sections: list[SchemeSectionOut]


class SchemesListResponse(BaseModel):
    """Paginated/filtered list of verified schemes."""

    corpus_version: str
    last_verified: str
    total: int
    schemes: list[SchemeSummaryOut]


class FeedbackRequest(BaseModel):
    """Citizen feedback submission for answer/eligibility quality tracking."""

    query: Optional[str] = Field(default=None, max_length=600)
    scheme_id: Optional[str] = Field(default=None, max_length=100)
    rating: int = Field(..., ge=1, le=5)
    helpful: bool
    comment: Optional[str] = Field(default=None, max_length=1000)
    language: Literal["en", "te", "bilingual"] = Field(default="en")


class FeedbackResponse(BaseModel):
    """Persisted feedback confirmation."""

    feedback_id: int
    status: str
    created_at: str


class HealthResponse(BaseModel):
    """Service health and corpus readiness check."""

    status: str
    app_name: str
    version: str
    schemes_loaded: int
    corpus_version: str
    db_ready: bool
