# Regional Language Government Scheme Assistant (`PrajaSahaya`)

A bilingual (**English + Telugu `తెలుగు`**) civic-tech RAG and deterministic eligibility assistant that helps citizens navigate government welfare schemes without hallucinated policy claims.

---

## Overview & Problem

Citizens frequently struggle to determine which central or state welfare schemes they qualify for because official circulars and portal guidelines are fragmented across dense English and Telugu PDFs, differ across jurisdictions, and use domain-specific terms. Meanwhile, unconstrained LLMs often hallucinate benefit amounts, income ceilings, or eligibility rules.

**PrajaSahaya** solves this with:
1. A **verified offline bilingual corpus** (`data/schemes_corpus.json`) covering **10 welfare schemes** across farmer support, scholarships & schooling, cashless healthcare, affordable housing, MSME loans, and social security pensions — each containing Unicode Telugu script, Romanized Telugu transliteration tags, official portal links, and section-level citations.
2. A **Hybrid Bilingual Retriever + Strict Abstention Guard** that answers strictly from retrieved policy sections and abstains cleanly when confidence falls below threshold.
3. A **Deterministic Rule-Based Eligibility Engine** that evaluates citizen profiles (`age`, `annual_income_inr`, `occupation`, `state`, `gender`, `landholding_acres`) against exact rule thresholds and explains every matched and unmet criterion in English and Telugu.

---

## Motivation & Objectives

- **Zero-Hallucination Policy Grounding**: Every answer links directly to verified `section_id` quotes and official government portals, abstaining on out-of-scope queries.
- **Script & Transliteration Inclusivity**: Supports English queries, Unicode Telugu script (`\u0C00-\u0C7F`), and Romanized Telugu transliteration (e.g., `rythu bharosa`, `vidya deevena`, `aarogyasri`, `talliki vandanam`).
- **Transparent Eligibility Decisions**: Replaces opaque yes/no guesses with deterministic criterion-by-criterion audit trails in both languages.
- **Full-Stack Production Readiness**: Clean FastAPI backend, parameterized SQLite persistence, responsive single-page web UI, isolated `pytest` suite, and container/cloud deployment manifests.

---

## Key Features

- **10 Verified Bilingual Welfare Schemes**:
  - *Farmer Support*: Annadata Sukhibhava / Rythu Bharosa & PM-KISAN
  - *Scholarships & Schooling*: Post-Matric Tuition Fee Reimbursement (Vidya Deevena / ePASS), Hostel Allowance (Vasathi Deevena), Talliki Vandanam / Amma Vodi
  - *Healthcare*: Dr. YSR Aarogyasri / Rajiv Aarogyasri Cashless Healthcare
  - *Housing*: Indiramma Indlu & PMAY Affordable Housing Grant
  - *MSME Loans*: Pradhan Mantri MUDRA Yojana (Shishu/Kishore/Tarun), PMEGP Margin Subsidy
  - *Pensions*: NTR Bharosa / Aasara Social Security Pension, Atal Pension Yojana (APY)
- **Hybrid NLP Retrieval**: Character n-gram (`char_wb` 3–5) TF-IDF for Telugu agglutinative morphology + word/bigram TF-IDF + bilingual glossary expansion + domain grounding guard.
- **FastAPI REST API + Root Aliases**: `/api/ask` (`/ask`), `/api/check-eligibility` (`/check-eligibility`), `/api/schemes` (`/schemes`), `/api/schemes/{scheme_id}`, `/api/feedback` (`/feedback`), and `/health`.
- **Interactive Bilingual Web UI (`/`)**: Language toggle (`Bilingual / ద్విభాషా`, `English`, `తెలుగు`), RAG Q&A chat with clickable citation modals, Interactive Eligibility Wizard with quick citizen personas, and searchable scheme corpus explorer.
- **SQLite Audit & Feedback Logging**: Parameterized `sqlite3` persistence for query logs, eligibility checks, and citizen helpfulness ratings.

---

## Tech Stack

- **Backend**: Python, FastAPI, Pydantic v2, Uvicorn
- **NLP & Retrieval**: `scikit-learn` (`TfidfVectorizer`, cosine similarity), `numpy`, custom bilingual Telugu/English normalization & language detection
- **Database**: SQLite (`sqlite3` with parameterized queries)
- **Frontend**: Vanilla HTML5, CSS3, ES6+ JavaScript (served directly by FastAPI at `/`)
- **Testing**: `pytest`, `httpx` / `fastapi.testclient.TestClient`

---

## Architecture

```mermaid
flowchart LR
    UI["Bilingual Web UI (/)<br/>English / తెలుగు Toggle"] --> API["FastAPI Backend<br/>/api/ask, /api/check-eligibility, /api/schemes, /api/feedback"]
    API --> NLP["Language Detector & Bilingual Normalizer<br/>(English, Telugu Unicode, Transliteration)"]
    NLP --> RET["Hybrid Retriever<br/>(Char TF-IDF + Word TF-IDF + Tag Match)"]
    RET --> CORPUS["Verified Offline Corpus<br/>data/schemes_corpus.json (10 Schemes)"]
    RET --> GUARD{"Score >= 0.18 & Grounded?"}
    GUARD -- "Yes" --> RAG["Grounded Answer Synthesizer<br/>+ Section Citations"]
    GUARD -- "No" --> ABSTAIN["Strict Abstention Guard<br/>(Zero Hallucination)"]
    API --> ELIG["Deterministic Eligibility Engine<br/>(Age, Income, Occupation, State, Gender, Land)"]
    ELIG --> CORPUS
    API --> DB["SQLite Persistence<br/>(query_logs, eligibility_logs, feedback)"]
```

---

## Directory Structure

```text
Regional_Language_Govt_Scheme_Assistant/
├── backend/
│   ├── __init__.py
│   ├── app.py                     # FastAPI app, lifespan wiring, API routes & static UI mount
│   ├── config.py                  # Environment-driven Settings dataclass
│   ├── db.py                      # Parameterized SQLite manager
│   ├── models.py                  # Pydantic v2 request/response schemas
│   └── services/
│       ├── __init__.py
│       ├── corpus_loader.py       # Typed loader for data/schemes_corpus.json
│       ├── eligibility.py         # Deterministic 7-rule eligibility engine
│       ├── nlp_utils.py           # Telugu/English detection & bilingual query expansion
│       ├── rag_engine.py          # Grounded answer synthesis + abstention guard
│       └── retriever.py           # Hybrid char_wb + word TF-IDF + keyword retriever
├── data/
│   └── schemes_corpus.json        # 10 verified bilingual English + Telugu welfare schemes
├── deploy/
│   ├── .env.example
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── render.yaml
├── docs/
│   └── ARCHITECTURE.md
├── frontend/
│   ├── app.js                     # Bilingual UI logic, RAG chat, citation modal, wizard
│   ├── index.html                 # Single-page responsive interface
│   └── styles.css                 # Civic-tech theme with Noto Sans Telugu support
├── tests/
│   ├── conftest.py                # Isolated tmp_path SQLite DB & TestClient fixtures
│   ├── test_api_and_db.py         # End-to-end API, validation, static UI & SQLite tests
│   ├── test_eligibility.py        # Positive, negative & boundary rule tests
│   └── test_retriever_and_rag.py  # EN retrieval, Telugu script, translit & abstention tests
├── .gitignore
├── README.md
└── requirements.txt
```

---

## Prerequisites & Setup

- Python 3.11+ (tested with Python 3.14.0)

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. (Optional) Configure environment variables
cp deploy/.env.example .env
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `CORPUS_PATH` | `data/schemes_corpus.json` | Path to verified bilingual scheme corpus |
| `DB_PATH` | `data/assistant.db` | SQLite database file path |
| `RETRIEVAL_MIN_SCORE` | `0.18` | Minimum hybrid score before triggering abstention |
| `TOP_K_CITATIONS` | `3` | Maximum citations returned per RAG response |

---

## Verified Run & Test Commands

### Run the Web Application Locally

```bash
uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000
```

Then open `http://localhost:8000/` in a browser (interactive Swagger docs available at `http://localhost:8000/docs`).

### Run the Automated Test Suite

```bash
python -m pytest tests -v
```

**Observed Test Results**:
- `32 passed, 0 failed` across `tests/test_api_and_db.py`, `tests/test_eligibility.py`, and `tests/test_retriever_and_rag.py`, covering:
  - English retrieval accuracy across farmer, scholarship, healthcare, housing, MSME loan, and pension schemes
  - Telugu Unicode script retrieval (`రైతు భరోసా`, `ఆరోగ్యశ్రీ`, `విద్యా దీవెన`, `వృద్ధాప్య పింఛను`, `ముద్రా యోజన`)
  - Romanized Telugu transliteration retrieval (`rythu bharosa`, `aarogyasri`, `talliki vandanam`)
  - Strict out-of-scope abstention guard (both English and Telugu out-of-domain queries)
  - Deterministic positive, negative, gender/state-restricted, and boundary eligibility checks
  - FastAPI endpoints (`/health`, `/api/ask`, `/ask`, `/api/check-eligibility`, `/check-eligibility`, `/api/schemes`, `/api/feedback`, `/feedback`), validation (`404`/`422`), static frontend serving (`/`), and isolated `tmp_path` SQLite persistence

---

## Deployment (`deploy/`)

Deployment manifests are provided under `deploy/`:
- `deploy/Dockerfile` & `deploy/docker-compose.yml` for containerized runs:
  ```bash
  docker compose -f deploy/docker-compose.yml up --build
  ```
- `deploy/render.yaml` for Render Python web service deployment.

*Note: `deploy/Dockerfile` and `deploy/docker-compose.yml` are ready for container environments; a local Docker image build was not executed because a Docker daemon is not installed on the local Windows development host.*

---

## Limitations

- **Offline Static Corpus**: Policy details reflect the 10 curated schemes in `data/schemes_corpus.json` rather than live scraping of state portals; periodic manual updates are required when government benefit caps change.
- **Lexical/TF-IDF Hybrid Retrieval**: Retrieval relies on character/word TF-IDF and a curated bilingual Telugu-English glossary rather than dense multilingual neural embeddings, keeping inference fast and 100% offline while limiting deep paraphrasing across unseen vocabulary.
- **Simplified Eligibility Rules**: Evaluates structured quantitative criteria (`age`, `annual_income_inr`, `occupation`, `state`, `gender`, `landholding_acres`, `is_student`); document-level checks (e.g., Aadhaar NPCI seeding, SADAREM disability percentage certificates) remain advisory via cited policy sections.
