"""Hybrid TF-IDF (word + char_wb) + bilingual keyword/transliteration retriever."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.services.corpus_loader import CorpusData, SectionChunk
from backend.services.nlp_utils import TOKEN_RE, expand_bilingual_query, tokenize


@dataclass(frozen=True)
class RetrievedChunk:
    """Ranked section chunk with component and combined relevance scores."""

    chunk: SectionChunk
    score: float
    char_score: float
    word_score: float
    lexical_score: float


class HybridBilingualRetriever:
    """
    Hybrid retriever combining:
      1. Character n-gram TF-IDF (3-5 chars) for Telugu agglutination & transliteration variants.
      2. Word/bigram TF-IDF across bilingual English + Telugu Unicode + transliteration fields.
      3. Bilingual domain-token & scheme-tag overlap scoring.
    """

    def __init__(self, corpus: CorpusData) -> None:
        self.corpus = corpus
        self.chunks = list(corpus.chunks)
        self._chunk_docs: list[str] = []
        self._chunk_tokens: list[set[str]] = []
        self._scheme_aliases: list[set[str]] = []

        for chunk in self.chunks:
            doc_text = " ".join(
                [
                    chunk.scheme_name_en,
                    chunk.scheme_name_te,
                    chunk.category.replace("_", " "),
                    chunk.jurisdiction,
                    chunk.section_title_en,
                    chunk.section_title_te,
                    chunk.content_en,
                    chunk.content_te,
                    chunk.benefits_en,
                    chunk.benefits_te,
                    " ".join(chunk.keywords),
                    " ".join(chunk.transliteration_tags),
                    " ".join(chunk.scheme_transliteration_tags),
                ]
            )
            self._chunk_docs.append(doc_text)
            toks = set(tokenize(doc_text))
            # Also include raw normalized subtokens from tags and keywords
            for tag in (*chunk.keywords, *chunk.transliteration_tags, *chunk.scheme_transliteration_tags):
                for sub in TOKEN_RE.findall(tag.lower()):
                    toks.add(sub)
            self._chunk_tokens.append(toks)

            aliases: set[str] = set()
            for tag in (*chunk.scheme_transliteration_tags, *chunk.transliteration_tags):
                aliases.add(tag.lower().strip())
                for sub in TOKEN_RE.findall(tag.lower()):
                    if len(sub) >= 3:
                        aliases.add(sub)
            self._scheme_aliases.append(aliases)

        self._char_vectorizer = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            sublinear_tf=True,
            lowercase=True,
        )
        self._word_vectorizer = TfidfVectorizer(
            analyzer="word",
            ngram_range=(1, 2),
            token_pattern=r"(?u)[\w\u0C00-\u0C7F]+",
            sublinear_tf=True,
            lowercase=True,
        )

        if self._chunk_docs:
            self._char_matrix = self._char_vectorizer.fit_transform(self._chunk_docs)
            self._word_matrix = self._word_vectorizer.fit_transform(self._chunk_docs)
        else:
            self._char_matrix = None
            self._word_matrix = None

    def retrieve(self, query: str, top_k: int = 3) -> list[RetrievedChunk]:
        """Rank all policy section chunks for a query in English, Telugu, or transliteration."""
        if not self.chunks or self._char_matrix is None or self._word_matrix is None:
            return []

        expanded_query, expanded_tokens = expand_bilingual_query(query)
        raw_tokens = tokenize(query)
        if not raw_tokens and not expanded_tokens:
            return []

        q_char_vec = self._char_vectorizer.transform([expanded_query])
        q_word_vec = self._word_vectorizer.transform([expanded_query])

        char_sims = cosine_similarity(q_char_vec, self._char_matrix).ravel()
        word_sims = cosine_similarity(q_word_vec, self._word_matrix).ravel()

        q_lower = query.lower()
        expanded_set = set(expanded_tokens)
        raw_set = set(raw_tokens)

        results: list[RetrievedChunk] = []
        for idx, chunk in enumerate(self.chunks):
            c_sim = float(char_sims[idx])
            w_sim = float(word_sims[idx])

            chunk_toks = self._chunk_tokens[idx]
            # Token match (exact or Telugu prefix/stem overlap)
            matched = 0
            for q_tok in expanded_set:
                if q_tok in chunk_toks:
                    matched += 1
                elif len(q_tok) >= 4 and any(
                    ct.startswith(q_tok) or q_tok.startswith(ct)
                    for ct in chunk_toks
                    if len(ct) >= 4
                ):
                    matched += 1

            denom = max(len(expanded_set), 1)
            lexical = min(matched / denom, 1.0)

            # Scheme/tag phrase boost when explicit scheme name or transliteration tag appears
            alias_hit = 0.0
            for alias in self._scheme_aliases[idx]:
                if " " in alias and alias in q_lower:
                    alias_hit = max(alias_hit, 0.30)
                elif alias in raw_set:
                    alias_hit = max(alias_hit, 0.20)

            # Anti-hallucination guard: require genuine word or lexical grounding
            if w_sim < 0.01 and lexical < 0.05 and alias_hit == 0.0:
                combined = min(0.15 * c_sim, 0.08)
            else:
                combined = (0.40 * c_sim) + (0.35 * w_sim) + (0.25 * lexical) + alias_hit
                combined = float(np.clip(combined, 0.0, 1.0))

            results.append(
                RetrievedChunk(
                    chunk=chunk,
                    score=round(combined, 4),
                    char_score=round(c_sim, 4),
                    word_score=round(w_sim, 4),
                    lexical_score=round(lexical, 4),
                )
            )

        results.sort(key=lambda item: item.score, reverse=True)
        return results[:top_k]
