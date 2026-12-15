"""Loader and validator for the verified bilingual welfare schemes corpus."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class SectionChunk:
    """Single citable policy section belonging to a scheme."""

    scheme_id: str
    scheme_name_en: str
    scheme_name_te: str
    category: str
    jurisdiction: str
    official_portal: str
    helpline: str
    section_id: str
    section_title_en: str
    section_title_te: str
    content_en: str
    content_te: str
    keywords: tuple[str, ...]
    transliteration_tags: tuple[str, ...]
    scheme_transliteration_tags: tuple[str, ...]
    scheme_summary_en: str
    scheme_summary_te: str
    benefits_en: str
    benefits_te: str


@dataclass(frozen=True)
class SchemeRecord:
    """Full structured scheme entry from schemes_corpus.json."""

    scheme_id: str
    category: str
    jurisdiction: str
    name_en: str
    name_te: str
    transliteration_tags: tuple[str, ...]
    official_portal: str
    helpline: str
    summary_en: str
    summary_te: str
    benefits_en: str
    benefits_te: str
    eligibility_rules: dict[str, Any]
    sections: tuple[SectionChunk, ...]


@dataclass(frozen=True)
class CorpusData:
    """Loaded corpus snapshot."""

    corpus_version: str
    last_verified: str
    schemes: tuple[SchemeRecord, ...]
    chunks: tuple[SectionChunk, ...]
    schemes_by_id: dict[str, SchemeRecord]


def load_corpus(corpus_path: Path) -> CorpusData:
    """Load and parse the verified JSON corpus into immutable domain records."""
    path = Path(corpus_path)
    if not path.exists():
        raise FileNotFoundError(f"Schemes corpus not found at {path}")

    with path.open("r", encoding="utf-8") as fh:
        raw = json.load(fh)

    schemes: list[SchemeRecord] = []
    chunks: list[SectionChunk] = []
    schemes_by_id: dict[str, SchemeRecord] = {}

    for item in raw.get("schemes", []):
        scheme_tags = tuple(item.get("transliteration_tags", []))
        scheme_chunks: list[SectionChunk] = []
        for sec in item.get("sections", []):
            chunk = SectionChunk(
                scheme_id=item["scheme_id"],
                scheme_name_en=item["name_en"],
                scheme_name_te=item["name_te"],
                category=item["category"],
                jurisdiction=item["jurisdiction"],
                official_portal=item["official_portal"],
                helpline=item["helpline"],
                section_id=sec["section_id"],
                section_title_en=sec["section_title_en"],
                section_title_te=sec["section_title_te"],
                content_en=sec["content_en"],
                content_te=sec["content_te"],
                keywords=tuple(sec.get("keywords", [])),
                transliteration_tags=tuple(sec.get("transliteration_tags", [])),
                scheme_transliteration_tags=scheme_tags,
                scheme_summary_en=item["summary_en"],
                scheme_summary_te=item["summary_te"],
                benefits_en=item["benefits_en"],
                benefits_te=item["benefits_te"],
            )
            scheme_chunks.append(chunk)
            chunks.append(chunk)

        record = SchemeRecord(
            scheme_id=item["scheme_id"],
            category=item["category"],
            jurisdiction=item["jurisdiction"],
            name_en=item["name_en"],
            name_te=item["name_te"],
            transliteration_tags=scheme_tags,
            official_portal=item["official_portal"],
            helpline=item["helpline"],
            summary_en=item["summary_en"],
            summary_te=item["summary_te"],
            benefits_en=item["benefits_en"],
            benefits_te=item["benefits_te"],
            eligibility_rules=dict(item.get("eligibility_rules", {})),
            sections=tuple(scheme_chunks),
        )
        schemes.append(record)
        schemes_by_id[record.scheme_id] = record

    return CorpusData(
        corpus_version=str(raw.get("corpus_version", "1.0.0")),
        last_verified=str(raw.get("last_verified", "")),
        schemes=tuple(schemes),
        chunks=tuple(chunks),
        schemes_by_id=schemes_by_id,
    )
