"""Grounded bilingual RAG answer synthesizer with strict no-hallucination abstention."""

from __future__ import annotations

from backend.models import AskResponse, Citation, LanguagePref
from backend.services.nlp_utils import detect_language
from backend.services.retriever import HybridBilingualRetriever, RetrievedChunk


class GroundedRAGEngine:
    """Synthesizes answers strictly from verified retrieved policy sections."""

    def __init__(self, retriever: HybridBilingualRetriever, min_score: float = 0.18) -> None:
        self.retriever = retriever
        self.min_score = min_score

    def answer(self, query: str, language: LanguagePref = "auto", top_k: int = 3) -> AskResponse:
        detected_lang = detect_language(query)
        if language == "auto":
            resp_lang = "bilingual" if detected_lang in ("te", "te_translit") else "en"
        else:
            resp_lang = language

        candidates = self.retriever.retrieve(query, top_k=top_k)
        top_score = candidates[0].score if candidates else 0.0

        if not candidates or top_score < self.min_score:
            return AskResponse(
                query=query,
                detected_language=detected_lang,
                response_language=resp_lang,
                abstained=True,
                confidence=round(top_score, 4),
                answer_en=(
                    "I cannot verify an answer to this question from the official government "
                    "welfare scheme corpus. To avoid misinformation, I only respond to questions "
                    "grounded in our 10 verified welfare schemes (farmer support, scholarships, "
                    "healthcare, housing, MSME loans, and pensions)."
                ),
                answer_te=(
                    "అధికారిక ప్రభుత్వ సంక్షేమ పథకాల సమాచార నిధిలో ఈ ప్రశ్నకు సంబంధించిన "
                    "ధృవీకరించబడిన సమాచారం లభించలేదు. తప్పుడు సమాచారాన్ని నివారించేందుకు, "
                    "ధృవీకరించబడిన 10 సంక్షేమ పథకాల (రైతు సహాయం, స్కాలర్‌షిప్‌లు, వైద్యం, "
                    "గృహ నిర్మాణం, MSME రుణాలు, పింఛన్లు) ఆధారంగా మాత్రమే సమాధానం ఇస్తాను."
                ),
                citations=[],
                matched_scheme_ids=[],
                abstention_reason=(
                    f"Top retrieval confidence ({top_score:.3f}) is below the strict "
                    f"grounding threshold ({self.min_score:.3f})."
                ),
            )

        # Keep only strong supporting chunks relative to top match and floor
        cutoff = max(self.min_score * 0.8, top_score * 0.5)
        grounded = [item for item in candidates if item.score >= cutoff]

        citations = [self._to_citation(item) for item in grounded]
        matched_ids = list(dict.fromkeys(item.chunk.scheme_id for item in grounded))

        primary = grounded[0].chunk
        supporting_en: list[str] = []
        supporting_te: list[str] = []

        for item in grounded[:2]:
            c = item.chunk
            supporting_en.append(f"[{c.section_id} — {c.section_title_en}] {c.content_en}")
            supporting_te.append(f"[{c.section_id} — {c.section_title_te}] {c.content_te}")

        answer_en = (
            f"Based on verified policy records for **{primary.scheme_name_en}** "
            f"({primary.jurisdiction}): {primary.benefits_en}\n\n"
            + "\n".join(supporting_en)
            + f"\n\nOfficial Portal: {primary.official_portal} (Helpline: {primary.helpline})"
        )

        answer_te = (
            f"**{primary.scheme_name_te}** ({primary.jurisdiction}) అధికారిక వివరాల ప్రకారం: "
            f"{primary.benefits_te}\n\n"
            + "\n".join(supporting_te)
            + f"\n\nఅధికారిక పోర్టల్: {primary.official_portal} (హెల్ప్‌లైన్: {primary.helpline})"
        )

        return AskResponse(
            query=query,
            detected_language=detected_lang,
            response_language=resp_lang,
            abstained=False,
            confidence=round(top_score, 4),
            answer_en=answer_en,
            answer_te=answer_te,
            citations=citations,
            matched_scheme_ids=matched_ids,
            abstention_reason=None,
        )

    @staticmethod
    def _to_citation(item: RetrievedChunk) -> Citation:
        c = item.chunk
        return Citation(
            scheme_id=c.scheme_id,
            scheme_name_en=c.scheme_name_en,
            scheme_name_te=c.scheme_name_te,
            section_id=c.section_id,
            section_title_en=c.section_title_en,
            section_title_te=c.section_title_te,
            official_portal=c.official_portal,
            helpline=c.helpline,
            quote_en=c.content_en,
            quote_te=c.content_te,
            score=item.score,
        )
