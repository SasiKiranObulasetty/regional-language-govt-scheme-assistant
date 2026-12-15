"""FastAPI application for the Regional Language Government Scheme Assistant."""

from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Optional

from fastapi import APIRouter, FastAPI, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.config import Settings, get_settings
from backend.db import DatabaseManager
from backend.models import (
    AskRequest,
    AskResponse,
    EligibilityRequest,
    EligibilityResponse,
    FeedbackRequest,
    FeedbackResponse,
    HealthResponse,
    SchemeSectionOut,
    SchemesListResponse,
    SchemeSummaryOut,
)
from backend.services.corpus_loader import CorpusData, SchemeRecord, load_corpus
from backend.services.eligibility import EligibilityChecker, SchemeNotFoundError
from backend.services.rag_engine import GroundedRAGEngine
from backend.services.retriever import HybridBilingualRetriever


@dataclass
class AppContainer:
    """Initialized application services bound to app.state."""

    settings: Settings
    corpus: CorpusData
    retriever: HybridBilingualRetriever
    rag_engine: GroundedRAGEngine
    eligibility_checker: EligibilityChecker
    db: DatabaseManager


def build_container(settings: Optional[Settings] = None) -> AppContainer:
    """Create and wire all application services idempotently."""
    cfg = settings or get_settings()
    corpus = load_corpus(cfg.corpus_path)
    retriever = HybridBilingualRetriever(corpus)
    rag_engine = GroundedRAGEngine(retriever, min_score=cfg.retrieval_min_score)
    eligibility_checker = EligibilityChecker(corpus)
    db = DatabaseManager(cfg.db_path)
    db.init_db()
    return AppContainer(
        settings=cfg,
        corpus=corpus,
        retriever=retriever,
        rag_engine=rag_engine,
        eligibility_checker=eligibility_checker,
        db=db,
    )


def ensure_container(request: Request) -> AppContainer:
    """Return initialized AppContainer, lazily initializing if called outside lifespan."""
    container = getattr(request.app.state, "container", None)
    if container is None:
        container = build_container()
        request.app.state.container = container
    return container


def _scheme_to_out(scheme: SchemeRecord) -> SchemeSummaryOut:
    return SchemeSummaryOut(
        scheme_id=scheme.scheme_id,
        category=scheme.category,
        jurisdiction=scheme.jurisdiction,
        name_en=scheme.name_en,
        name_te=scheme.name_te,
        summary_en=scheme.summary_en,
        summary_te=scheme.summary_te,
        benefits_en=scheme.benefits_en,
        benefits_te=scheme.benefits_te,
        official_portal=scheme.official_portal,
        helpline=scheme.helpline,
        transliteration_tags=list(scheme.transliteration_tags),
        eligibility_rules=scheme.eligibility_rules,
        sections=[
            SchemeSectionOut(
                section_id=sec.section_id,
                section_title_en=sec.section_title_en,
                section_title_te=sec.section_title_te,
                content_en=sec.content_en,
                content_te=sec.content_te,
            )
            for sec in scheme.sections
        ],
    )


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    """Factory creating the configured FastAPI instance."""
    cfg = settings or get_settings()

    @asynccontextmanager
    async def app_lifespan(app_instance: FastAPI):
        if getattr(app_instance.state, "container", None) is None:
            app_instance.state.container = build_container(settings)
        yield

    application = FastAPI(
        title=cfg.app_name,
        version=cfg.app_version,
        description=(
            "Bilingual (English + Telugu) Government Welfare Scheme Assistant powered by "
            "hybrid TF-IDF + transliteration RAG with strict no-hallucination abstention "
            "and deterministic eligibility checking."
        ),
        lifespan=app_lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    if settings is not None:
        application.state.container = build_container(settings)

    router = APIRouter()

    @router.get("/health", response_model=HealthResponse, tags=["System"])
    def health(request: Request) -> HealthResponse:
        c = ensure_container(request)
        return HealthResponse(
            status="ok",
            app_name=c.settings.app_name,
            version=c.settings.app_version,
            schemes_loaded=len(c.corpus.schemes),
            corpus_version=c.corpus.corpus_version,
            db_ready=c.db.check_ready(),
        )

    @router.post("/ask", response_model=AskResponse, tags=["RAG"])
    def ask_question(payload: AskRequest, request: Request) -> AskResponse:
        c = ensure_container(request)
        response = c.rag_engine.answer(
            query=payload.query,
            language=payload.language,
            top_k=payload.top_k,
        )
        c.db.log_query(
            query=payload.query,
            detected_language=response.detected_language,
            abstained=response.abstained,
            confidence=response.confidence,
            matched_scheme_ids=response.matched_scheme_ids,
        )
        return response

    @router.post("/check-eligibility", response_model=EligibilityResponse, tags=["Eligibility"])
    def check_eligibility(payload: EligibilityRequest, request: Request) -> EligibilityResponse:
        c = ensure_container(request)
        try:
            result = c.eligibility_checker.evaluate(payload)
        except SchemeNotFoundError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(exc),
            ) from exc

        c.db.log_eligibility(
            age=payload.age,
            annual_income_inr=payload.annual_income_inr,
            occupation=payload.occupation,
            state=payload.state,
            gender=payload.gender,
            landholding_acres=payload.landholding_acres,
            eligible_count=result.eligible_count,
            evaluated_count=result.evaluated_count,
        )
        return result

    @router.get("/schemes", response_model=SchemesListResponse, tags=["Schemes"])
    def list_schemes(
        request: Request,
        category: Optional[str] = Query(default=None),
        q: Optional[str] = Query(default=None),
    ) -> SchemesListResponse:
        c = ensure_container(request)
        items = list(c.corpus.schemes)

        if category and category.lower() != "all":
            cat_lower = category.strip().lower()
            items = [s for s in items if s.category.lower() == cat_lower]

        if q and q.strip():
            needle = q.strip().lower()
            items = [
                s
                for s in items
                if needle in s.name_en.lower()
                or needle in s.name_te.lower()
                or needle in s.summary_en.lower()
                or needle in s.summary_te.lower()
                or any(needle in tag.lower() for tag in s.transliteration_tags)
            ]

        return SchemesListResponse(
            corpus_version=c.corpus.corpus_version,
            last_verified=c.corpus.last_verified,
            total=len(items),
            schemes=[_scheme_to_out(s) for s in items],
        )

    @router.get("/schemes/{scheme_id}", response_model=SchemeSummaryOut, tags=["Schemes"])
    def get_scheme(scheme_id: str, request: Request) -> SchemeSummaryOut:
        c = ensure_container(request)
        scheme = c.corpus.schemes_by_id.get(scheme_id)
        if scheme is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Scheme '{scheme_id}' not found.",
            )
        return _scheme_to_out(scheme)

    @router.post(
        "/feedback",
        response_model=FeedbackResponse,
        status_code=status.HTTP_201_CREATED,
        tags=["Feedback"],
    )
    def submit_feedback(payload: FeedbackRequest, request: Request) -> FeedbackResponse:
        c = ensure_container(request)
        if payload.scheme_id and payload.scheme_id not in c.corpus.schemes_by_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Unknown scheme_id '{payload.scheme_id}'.",
            )
        feedback_id, created_at = c.db.add_feedback(
            query=payload.query,
            scheme_id=payload.scheme_id,
            rating=payload.rating,
            helpful=payload.helpful,
            comment=payload.comment,
            language=payload.language,
        )
        return FeedbackResponse(
            feedback_id=feedback_id,
            status="recorded",
            created_at=created_at,
        )

    @router.get("/feedback", tags=["Feedback"])
    def get_recent_feedback(
        request: Request,
        limit: int = Query(default=10, ge=1, le=50),
    ) -> dict:
        c = ensure_container(request)
        return {"items": c.db.list_recent_feedback(limit=limit)}

    # Mount both /api/* and root paths so clients using either convention work seamlessly
    application.include_router(router, prefix="/api")
    application.include_router(router)

    frontend_dir = cfg.frontend_dir
    if frontend_dir.exists():
        @application.get("/", include_in_schema=False)
        def serve_index() -> FileResponse:
            return FileResponse(frontend_dir / "index.html")

        application.mount(
            "/",
            StaticFiles(directory=str(frontend_dir), html=True),
            name="frontend",
        )

    return application


app = create_app()
