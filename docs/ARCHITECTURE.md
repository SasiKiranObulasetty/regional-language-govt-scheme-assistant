# Architecture — Regional Language Government Scheme Assistant

## 1. System Overview
The Regional Language Government Scheme Assistant (`PrajaSahaya`) helps citizens navigate 10 verified Indian Central, Andhra Pradesh, and Telangana welfare schemes across English, Telugu Unicode script (`\u0C00-\u0C7F`), and Romanized Telugu transliteration.

```mermaid
flowchart LR
    UI["Bilingual Web UI (/)<br/>English / తెలుగు Toggle"] --> API["FastAPI Backend<br/>/api/ask, /api/check-eligibility, /api/schemes, /api/feedback"]
    API --> NLP["NLP & Language Detector<br/>(Unicode Telugu + Transliteration)"]
    NLP --> RET["Hybrid Retriever<br/>(Char TF-IDF + Word TF-IDF + Bilingual Glossary)"]
    RET --> CORPUS["Verified Offline Corpus<br/>data/schemes_corpus.json (10 Schemes)"]
    RET --> GUARD{"Confidence >= Threshold?"}
    GUARD -- "Yes" --> RAG["Grounded Answer Synthesizer<br/>+ Section Citations"]
    GUARD -- "No" --> ABSTAIN["Strict Abstention Guard<br/>(Zero Hallucination)"]
    API --> ELIG["Deterministic Eligibility Engine<br/>(Age, Income, Occupation, State, Gender, Land)"]
    ELIG --> CORPUS
    API --> DB["SQLite Audit & Feedback DB<br/>(Parameterized SQL)"]
```

## 2. Core Components

### 2.1 Verified Offline Bilingual Corpus (`data/schemes_corpus.json`)
- Contains 10 structured welfare schemes across 6 domains:
  - **Farmer Support**: Annadata Sukhibhava / Rythu Bharosa & PM-KISAN
  - **Scholarships & Schooling**: Vidya Deevena (Post-Matric Fee Reimbursement), Vasathi Deevena (Hostel), Talliki Vandanam / Amma Vodi
  - **Healthcare**: Dr. YSR Aarogyasri / Rajiv Aarogyasri Cashless Healthcare
  - **Housing**: Indiramma Indlu & PMAY Affordable Housing Grant
  - **MSME Loans**: PM MUDRA Yojana (PMMY), PMEGP Margin Subsidy
  - **Pensions**: NTR Bharosa / Aasara Social Security Pension, Atal Pension Yojana (APY)
- Each scheme contains English + Telugu Unicode fields, Romanized Telugu `transliteration_tags`, machine-evaluable `eligibility_rules`, `official_portal`, `helpline`, and section-level `sections[]`.

### 2.2 Hybrid Bilingual Retriever (`backend/services/retriever.py`)
- **Character n-gram TF-IDF (`char_wb`, 3–5)**: Captures Telugu agglutinative inflections (e.g., `రైతు` vs `రైతులకు`) and transliteration spelling variations (`rythu` vs `raithu`, `aarogyasri` vs `arogyasri`).
- **Word & Bigram TF-IDF (`[\w\u0C00-\u0C7F]+`)**: Captures exact English and Telugu policy terms.
- **Bilingual Domain Glossary (`backend/services/nlp_utils.py`)**: Expands matched policy concepts across Telugu Unicode, transliteration, and English without polluting out-of-scope queries.
- **Strict Grounding Guard**: When word similarity and lexical overlap are absent, or combined relevance falls below `RETRIEVAL_MIN_SCORE` (default `0.18`), `GroundedRAGEngine` abstains cleanly with zero fabricated citations.

### 2.3 Deterministic Rule-Based Eligibility Engine (`backend/services/eligibility.py`)
Evaluates 7 deterministic policy criteria without probabilistic guesswork:
1. Age (`min_age` – `max_age`)
2. Annual family income (`<= max_annual_income_inr`)
3. Occupation (`allowed_occupations`)
4. State jurisdiction (`Andhra Pradesh`, `Telangana`, `All India`, including `AP`/`TS` normalization)
5. Gender (`allowed_genders`)
6. Cultivable landholding (`min_landholding_acres` – `max_landholding_acres`)
7. Active student enrollment (`requires_student`)

### 2.4 Persistence Layer (`backend/db.py`)
- Parameterized SQLite queries (`query_logs`, `eligibility_logs`, `feedback`).
- Isolated temporary SQLite database used in automated tests via `DB_PATH` / `Settings` injection.
