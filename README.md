# Cloud Counselage — AI Support Chatbot

An AI-powered internship support chatbot built with **FastAPI**, **ChromaDB**, **SQLAlchemy**, **React**, and **Vite**, featuring genuine **Retrieval-Augmented Generation (RAG)** with local **all-MiniLM-L6-v2** embeddings, **TXT / Markdown / PDF** document ingestion, Google Gemini grounded responses, a TF-IDF fallback engine, multi-turn session history, analytics, and Telegram webhook support.

---

## Table of Contents

- [1. Project Overview](#1-project-overview)
- [2. Key Features](#2-key-features)
- [3. Technology Stack](#3-technology-stack)
- [4. System Architecture](#4-system-architecture)
- [5. RAG Workflow](#5-rag-workflow)
- [6. ChromaDB Implementation](#6-chromadb-implementation)
- [7. Project Folder Structure](#7-project-folder-structure)
- [8. Installation and Setup](#8-installation-and-setup)
- [9. Environment Variables](#9-environment-variables)
- [10. Running the Application](#10-running-the-application)
- [11. Document Ingestion](#11-document-ingestion)
- [12. API Documentation](#12-api-documentation)
- [13. Testing](#13-testing)
- [14. Screenshots](#14-screenshots)
- [15. Security](#15-security)
- [16. Limitations](#16-limitations)
- [17. Future Improvements](#17-future-improvements)
- [18. Internship Project Information](#18-internship-project-information)
- [19. License](#19-license)

---

## 1. Project Overview

**Cloud Counselage — AI Support Chatbot** is an internship support portal designed to automate responses to common student and intern queries (Account Support, Login Problems, Technical Issues, Troubleshooting, and Program Information) while preserving a clear path to human escalation.

### Problem & Motivation
Support teams handling internship cohorts receive high volumes of repetitive questions regarding account activation, password resets, task submissions, and certificates. Manually answering these slows response times and increases support workload.

### How AI Improves the Experience
- **Semantic Vector Retrieval (RAG)**: Indexes FAQs and uploaded support documents (`.txt`, `.md`, `.pdf`) into persistent **ChromaDB** using local 384-dimensional **all-MiniLM-L6-v2** embeddings.
- **Context-Grounded LLM Responses**: Injects retrieved document chunks, source metadata, and recent conversation history into a structured prompt for Google Gemini.
- **Zero-Downtime Local Fallback**: When `GEMINI_API_KEY` is unset or an external API call fails, the system automatically falls back to local TF-IDF + ChromaDB retrieval.

> *Note: This project was developed as part of a Cloud Counselage AI Internship assignment. It uses demonstration support data (`[Demo Support Data]`) and does not represent an official Cloud Counselage production system or endorsement.*

---

## 2. Key Features

- **Genuine RAG Pipeline**: Semantic vector search via persistent ChromaDB combined with grounded prompt construction.
- **Persistent ChromaDB Vector Store**: Stores document and FAQ embeddings locally on disk using `chromadb.PersistentClient`.
- **Local Embedding Model**: Generates consistent 384-dimensional embeddings locally using `ONNXMiniLM_L6_V2` (`all-MiniLM-L6-v2`) via `onnxruntime`—no external API key required for embeddings.
- **Multi-Format Document Ingestion**: Supports `.txt`, `.md`/`.markdown`, and `.pdf` (via `pypdf`) with configurable `chunk_size` and `chunk_overlap`.
- **Source Attribution**: Returns structured `sources` metadata (`source`, `source_type`, `category`, `score`, `chunk_index`, `snippet`) in chat responses.
- **Gemini LLM Integration**: Generates natural, grounded responses via Google Gemini (`gemini-2.0-flash` by default) when configured.
- **TF-IDF + Keyword Fallback**: Preserves local FAQ scoring (`backend/app/ai/knowledge_base.py`) as a complementary retriever and offline fallback.
- **Intent & Sentiment Detection**: Classifies `ESCALATE`, `GREETING`, `THANKS`, `FAREWELL`, `UNCLEAR`, and `FAQ` intents and computes a rule-based sentiment score (`-1.0` to `+1.0`).
- **Multi-Turn Conversation History**: Persists sessions and messages in SQLite/PostgreSQL, with recent context cached in Redis (or an in-memory `deque` fallback).
- **Admin Authentication & Knowledge Management**: JWT-protected endpoints for FAQ CRUD (`/api/v1/faq/`) and document ingestion/deletion (`/api/v1/documents/`).
- **Analytics & Telegram Integration**: Tracks query counts, deflection rate, and escalations (`/api/v1/analytics/stats`), and processes Telegram updates (`/api/v1/telegram/webhook`).

---

## 3. Technology Stack

| Layer | Technology | Role in This Repository |
| :--- | :--- | :--- |
| **Backend** | Python (tested on 3.14.4) | Core backend runtime |
| | FastAPI | REST API framework, OpenAPI docs, CORS, lifespan hooks |
| | SQLAlchemy | ORM models and relational database persistence |
| | Pydantic / Pydantic Settings | Request/response validation and `.env` configuration |
| **AI & RAG** | ChromaDB (`chromadb`) | Persistent local vector database (`PersistentClient`, cosine space) |
| | `all-MiniLM-L6-v2` (ONNX) | Local 384-dim embedding model (`DefaultEmbeddingFunction`) |
| | `pypdf` | PDF text extraction for document ingestion |
| | Google Gemini (`google-generativeai`) | Optional LLM response generation (`GeminiClient`) |
| | Custom TF-IDF Scorer | Complementary FAQ retriever & offline fallback (`knowledge_base.py`) |
| **Frontend** | React 18 & Vite 5 | Single-page application and dev/build tooling |
| | React Router DOM 6 | Client-side routing (`/`, `/knowledge-base`, `/dashboard`) |
| | Axios & Lucide React | API client and UI icons |
| | HTML & Custom CSS | Glassmorphism dark-mode UI |
| **Database & Cache** | SQLite (default) / PostgreSQL (optional) | Relational storage (`users`, `chat_sessions`, `messages`, `feedback`, `faq_data`, `escalations`) |
| | Redis (optional) / In-Memory Fallback | Short-term chat history cache and sliding-window rate limiting |
| **DevOps & Testing** | Pytest & FastAPI `TestClient` | Automated unit, RAG, persistence, and API tests |
| | Docker, Docker Compose, Nginx | Containerized multi-service deployment configuration |

---

## 4. System Architecture

```mermaid
flowchart TD
    U["User (Web / Telegram)"] --> FE["React Frontend (Vite) or Telegram Webhook"]
    FE --> API["FastAPI Backend (/api/v1/chat/webhook or /api/v1/telegram/webhook)"]
    API --> RL["Rate Limiter & Session Context (Redis / In-Memory Fallback)"]
    API --> DB[("Relational DB: SQLite / PostgreSQL")]
    API --> PIPE["process_chat_message()"]

    PIPE --> INT["detect_intent_and_sentiment()"]
    INT -->|ESCALATE / GREETING / THANKS / FAREWELL / UNCLEAR| DIRECT["Direct Rule-Based Response (+ Escalation DB Log)"]

    INT -->|FAQ| VEC["Query Embedding (all-MiniLM-L6-v2, 384-dim)"]
    VEC --> CHROMA[("ChromaDB PersistentClient — Cosine Similarity Search")]
    PIPE --> TFIDF["search_faqs_with_scores() — TF-IDF Fallback"]

    CHROMA --> CTX["Context Construction + Source Attribution"]
    TFIDF --> CTX

    CTX --> CHECK_LLM{"GEMINI_API_KEY configured?"}
    CHECK_LLM -->|Yes| PROMPT["build_rag_prompt(question, retrieved_chunks, chat_history)"]
    PROMPT --> GEMINI["GeminiClient.generate()"]
    GEMINI -->|Success| AI_RESP["Grounded AI Response + Sources (response_source = 'ai')"]
    GEMINI -->|Error| LOCAL_FB

    CHECK_LLM -->|No| LOCAL_FB{"Local Match Found?"}
    LOCAL_FB -->|FAQ Match| FAQ_RESP["FAQ Answer + Sources (response_source = 'faq')"]
    LOCAL_FB -->|Document Chunk| RAG_RESP["Grounded Chunk Excerpt + Sources (response_source = 'rag')"]
    LOCAL_FB -->|None| CLARIFY["Clarifying Fallback (response_source = 'fallback')"]

    DIRECT --> SAVE["Save Bot Message to DB & Cache"]
    AI_RESP --> SAVE
    FAQ_RESP --> SAVE
    RAG_RESP --> SAVE
    CLARIFY --> SAVE
    SAVE --> FE
```

---

## 5. RAG Workflow

1. **Document Ingestion**: Administrators upload `.txt`, `.md`, or `.pdf` files via `POST /api/v1/documents/ingest`, and startup `init_db()` automatically indexes seeded FAQs plus documents in `backend/app/data/knowledge_docs/`.
2. **Text Extraction**: `extract_text_from_bytes()` in [backend/app/ai/ingestion.py](backend/app/ai/ingestion.py) decodes UTF-8/Latin-1 text or extracts page text from PDFs using `pypdf.PdfReader`.
3. **Chunking**: `chunk_text()` splits text into overlapping chunks (`RAG_CHUNK_SIZE=500`, `RAG_CHUNK_OVERLAP=100` by default) while preferring paragraph, newline, sentence, or word boundaries.
4. **Embedding Generation**: `ChromaVectorStore` embeds chunks into 384-dimensional vectors using the local `all-MiniLM-L6-v2` ONNX model.
5. **ChromaDB Storage**: Chunks, embeddings, and metadata (`source`, `source_type`, `file_type`, `category`, `chunk_index`, `total_chunks`) are upserted into `chromadb.PersistentClient`.
6. **User Query Embedding**: Incoming user questions are embedded with the same `all-MiniLM-L6-v2` model.
7. **Semantic Similarity Search**: `vector_store.query()` retrieves top-`K` (`RAG_TOP_K=3`) chunks using cosine distance (`1 - distance >= RAG_MIN_SIMILARITY`), complemented by TF-IDF FAQ scoring.
8. **Context Construction**: `_retrieve_context()` formats retrieved chunks with `[Source: ... | Category: ... | Relevance: ...]` headers and recent chat history via `build_rag_prompt()`.
9. **LLM Response Generation**: When `GEMINI_API_KEY` is configured, `GeminiClient.generate()` produces a grounded answer; otherwise, the top FAQ or document chunk is returned locally.
10. **Source Attribution**: `ChatResponse.sources` returns the retrieved source metadata alongside `response_source` (`"ai"`, `"faq"`, `"rag"`, or `"fallback"`).

---

## 6. ChromaDB Implementation

Implemented in [backend/app/ai/vector_store.py](backend/app/ai/vector_store.py) (`ChromaVectorStore`):

- **Client**: `chromadb.PersistentClient(path=self.persist_dir)` (defaults to `backend/chroma_db`).
- **Collection**: `support_knowledge_base` configured with `metadata={"hnsw:space": "cosine"}` and `DefaultEmbeddingFunction()` (`all-MiniLM-L6-v2`, 384 dimensions).
- **Document IDs**:
  - Seeded/Admin FAQs: `faq_<faq_id>`
  - Ingested Document Chunks: `doc_<sanitized_filename>_<chunk_index>`
- **Metadata**: `source`, `source_type` (`"faq"` or `"document"`), `category`, `file_type`, `chunk_index`, `total_chunks`, `faq_id`, `question`.
- **Persistence Across Restarts**: Verified by `test_chromadb_persistence_across_restart` in [backend/tests/test_rag_chromadb.py](backend/tests/test_rag_chromadb.py), which ingests data, drops client handles (`reset_connection()`), re-instantiates `PersistentClient` on the same directory, and verifies retrieval succeeds.

---

## 7. Project Folder Structure

```text
ai-support-chatbox-main/
├── .github/workflows/deploy.yml
├── backend/
│   ├── app/
│   │   ├── ai/
│   │   │   ├── __init__.py
│   │   │   ├── chain.py            # Unified Intent + ChromaDB RAG + TF-IDF Fallback + Gemini
│   │   │   ├── ingestion.py        # TXT/MD/PDF extraction, chunking, ChromaDB ingestion
│   │   │   ├── intent.py           # Rule-based intent & sentiment classifier
│   │   │   ├── knowledge_base.py   # TF-IDF + keyword-overlap FAQ fallback
│   │   │   ├── llm_setup.py        # Lazy Google Gemini SDK wrapper
│   │   │   ├── prompts.py          # Source-grounded RAG prompt builder
│   │   │   └── vector_store.py     # Persistent ChromaDB + all-MiniLM-L6-v2 embeddings
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── deps.py
│   │   │   └── endpoints/
│   │   │       ├── analytics.py
│   │   │       ├── auth.py
│   │   │       ├── chat.py
│   │   │       ├── documents.py    # Document ingestion, listing, deletion
│   │   │       ├── faq.py          # FAQ CRUD + ChromaDB sync
│   │   │       └── telegram.py
│   │   ├── core/                   # config.py, database.py, logging_config.py, security.py
│   │   ├── crud/                   # crud_chat.py, crud_faq.py, crud_user.py
│   │   ├── data/
│   │   │   ├── knowledge_docs/
│   │   │   │   └── internship_support_guide.md
│   │   │   └── seed_faqs.py
│   │   ├── db/redis.py
│   │   ├── models/                 # user.py, chat.py, faq.py, analytics.py
│   │   ├── schemas/                # chat.py, faq.py, token.py, user.py
│   │   ├── services/platforms/telegram_bot.py
│   │   └── main.py
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_chatbot_api.py     # 10 API & pipeline tests
│   │   └── test_rag_chromadb.py    # 5 RAG, embedding, ingestion & persistence tests
│   ├── Dockerfile
│   └── requirements.txt
├── docs/
│   ├── Interview_QA_Resume.md
│   └── Project_Report.md
├── frontend/                       # React 18 + Vite 5 SPA
├── nginx/nginx.conf
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

---

## 8. Installation and Setup

All commands below use **Windows PowerShell** from the repository root:

```powershell
# 1. Backend virtual environment & dependencies
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd ..

# 2. Frontend dependencies
cd frontend
npm install
cd ..

# 3. Environment configuration
Copy-Item .env.example .env
```

Set `GEMINI_API_KEY` in `.env` if you want Gemini AI responses; leave it empty to run with local ChromaDB + TF-IDF fallback.

---

## 9. Environment Variables

Defined in [.env.example](.env.example) and [backend/app/core/config.py](backend/app/core/config.py):

| Variable | Required | Default | Description |
| :--- | :--- | :--- | :--- |
| `APP_ENV` | Optional | `development` | Runtime mode (`development`, `test`, or `production`) |
| `DATABASE_URL` | Optional | `""` | Full SQLAlchemy DB URL; defaults to `backend/chatbot.db` |
| `POSTGRES_USER` | Optional | `postgres` | PostgreSQL username (when `POSTGRES_SERVER` is set) |
| `POSTGRES_PASSWORD` | Required in Compose | `""` | PostgreSQL password (must be explicitly set in Docker Compose) |
| `POSTGRES_SERVER` | Optional | `""` | PostgreSQL host |
| `POSTGRES_PORT` | Optional | `5432` | PostgreSQL port |
| `POSTGRES_DB` | Optional | `chatbot_db` | PostgreSQL database name |
| `REDIS_URL` | Optional | `redis://localhost:6379/0` | Redis URL; falls back to in-memory cache if offline |
| `SECRET_KEY` | Required in Production | `change-this-secret-key-in-production` | JWT signing secret; in `production`, must be non-default and `>= 32` chars |
| `ALGORITHM` | Optional | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Optional | `10080` | JWT expiration duration in minutes |
| `ADMIN_USERNAME` | Optional | `None` | Initial admin username (must be paired with `ADMIN_PASSWORD`) |
| `ADMIN_PASSWORD` | Optional | `None` | Initial admin password (`>= 12` chars when set; no default admin is created) |
| `ADMIN_EMAIL` | Optional | `None` | Optional email for the bootstrapped administrator |
| `GEMINI_API_KEY` | Optional | `""` | Google Gemini API key |
| `GEMINI_MODEL` | Optional | `gemini-2.0-flash` | Gemini model identifier |
| `CHROMA_PERSIST_DIR` | Optional | `""` | ChromaDB persistence path; defaults to `backend/chroma_db` |
| `CHROMA_COLLECTION_NAME` | Optional | `support_knowledge_base` | ChromaDB collection name |
| `RAG_CHUNK_SIZE` | Optional | `500` | Default character chunk size for document ingestion |
| `RAG_CHUNK_OVERLAP` | Optional | `100` | Default character overlap between consecutive chunks |
| `RAG_TOP_K` | Optional | `3` | Number of ChromaDB chunks retrieved per query |
| `RAG_MIN_SIMILARITY` | Optional | `0.25` | Minimum cosine similarity threshold (`0.0`–`1.0`) |
| `TELEGRAM_BOT_TOKEN` | Optional | `""` | Telegram Bot API token |
| `TELEGRAM_WEBHOOK_SECRET` | Optional | `""` | Optional Telegram webhook secret |
| `MAX_MESSAGE_LENGTH` | Optional | `2000` | Maximum allowed message length |
| `RATE_LIMIT_PER_MINUTE` | Optional | `60` | Per-user/IP chat requests allowed per minute |

---

## 10. Running the Application

**Terminal 1 — FastAPI Backend:**
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 2 — React Frontend:**
```powershell
cd frontend
npm run dev
```

**Local URLs:**
- Frontend Portal: `http://localhost:3000`
- Health Check: `http://127.0.0.1:8000/health`
- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI Schema: `http://127.0.0.1:8000/api/v1/openapi.json`

---

## 11. Document Ingestion

Documents (`.txt`, `.md`, `.markdown`, `.pdf`, max 5 MB) can be ingested in two ways:

1. **Startup Directory Ingestion**: Place files in `backend/app/data/knowledge_docs/` (includes `internship_support_guide.md` out of the box).
2. **Admin Upload Endpoint** (`POST /api/v1/documents/ingest`):
```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/v1/documents/ingest" `
  -H "Authorization: Bearer <ADMIN_TOKEN>" `
  -F "file=@path\to\guide.pdf" `
  -F "category=Policy" `
  -F "chunk_size=500" `
  -F "chunk_overlap=100"
```

---

## 12. API Documentation

Base prefix for versioned endpoints: `/api/v1`.

### Health
- `GET /` — Welcome message and links
- `GET /health` — DB status, `ai_mode`, `faq_count`, `vector_chunks`, `embedding_model`

### Chat & Sessions
- `POST /api/v1/chat/webhook` — Process message through Intent + ChromaDB RAG + Gemini/Fallback (`ChatResponse` includes `sources`)
- `GET /api/v1/chat/sessions` — List chat sessions
- `POST /api/v1/chat/sessions` — Create a new session
- `GET /api/v1/chat/sessions/{session_id}/messages` — Retrieve session messages
- `DELETE /api/v1/chat/sessions/{session_id}/messages` — Clear session messages
- `DELETE /api/v1/chat/sessions/{session_id}` — Delete session
- `POST /api/v1/chat/feedback` — Submit 1–5 rating and comments

### Authentication
- `POST /api/v1/auth/login/access-token` — OAuth2 form login
- `POST /api/v1/auth/admin-login` — Admin JSON login (`username`, `password`)
- `GET /api/v1/auth/me` — Current authenticated user

### FAQ Management
- `GET /api/v1/faq/` — List/search FAQs
- `GET /api/v1/faq/categories` — List FAQ categories
- `POST /api/v1/faq/` — Create FAQ (Admin JWT; syncs to ChromaDB)
- `PUT /api/v1/faq/{faq_id}` — Update FAQ (Admin JWT; syncs to ChromaDB)
- `DELETE /api/v1/faq/{faq_id}` — Delete FAQ (Admin JWT; removes from ChromaDB)
- `POST /api/v1/faq/reconcile` — Reconcile ChromaDB FAQ vectors with SQL (Admin JWT)

### Document Ingestion
- `GET /api/v1/documents/` — List indexed ChromaDB sources, total chunks, and embedding model info (Admin JWT)
- `POST /api/v1/documents/ingest` — Upload & ingest `.txt`, `.md`, or `.pdf` (Admin JWT)
- `DELETE /api/v1/documents/{source_name}` — Remove document chunks for a source (Admin JWT; protects `faq_database`)

### Analytics & Telegram
- `GET /api/v1/analytics/stats` — Usage, deflection rate, and escalation metrics
- `POST /api/v1/telegram/webhook` — Telegram update webhook

---

## 13. Testing

### Backend Pytest Suite
```powershell
backend\.venv\Scripts\python.exe -m pytest backend\tests -v
```

**Observed Results (`20 passed in 32.97s`):**
- [backend/tests/test_chatbot_api.py](backend/tests/test_chatbot_api.py) (**10 tests**): Health, FAQ listing/CRUD, local FAQ fallback, unclear fallback, greeting/escalation, validation, session history/clear, mocked Gemini AI + failure fallback, Telegram webhook + feedback + analytics.
- [backend/tests/test_rag_chromadb.py](backend/tests/test_rag_chromadb.py) (**10 tests**):
  - `test_text_extraction_and_chunking_config` — TXT extraction, chunk size/overlap, invalid config rejection
  - `test_pdf_extraction_and_ingestion` — Real PDF extraction via `pypdf` and ChromaDB ingestion
  - `test_embedding_dimensions_consistency` — 384-dim `all-MiniLM-L6-v2` vectors and semantic cosine similarity ordering
  - `test_chromadb_persistence_across_restart` — Real `PersistentClient` reload after `reset_connection()`
  - `test_document_ingest_rag_context_and_end_to_end_chat` — Admin document auth/upload, local RAG retrieval with `sources`, mocked Gemini prompt inspection, and document deletion
  - `test_malformed_and_empty_uploads_return_400` — Corrupted PDF and empty upload rejection (`400`)
  - `test_protect_faq_vectors_from_document_deletion` — Rejects `faq_database` deletion and preserves FAQ vectors
  - `test_faq_vector_sync_failure_and_reconciliation` — `X-Vector-Sync-Status` header on sync failure and `/api/v1/faq/reconcile` recovery
  - `test_local_fallback_ranking_and_unrelated_query` — Strong semantic document precedence over weak FAQ overlap, plus unrelated query fallback
  - `test_startup_bundled_ingestion_does_not_overwrite_uploaded_doc` — Protects user-uploaded documents from startup bundled overwrite

### Frontend Production Build
```powershell
cd frontend
npm run build
```
**Observed Result:** `vite build` succeeded in `5.15s` (1,547 modules transformed into `frontend/dist/`).

---

## 14. Screenshots

No screenshot image files are currently included in the repository. Run the backend (`uvicorn`) and frontend (`npm run dev`) locally to view the **Support Chat**, **Knowledge Base**, and **Analytics & Telegram** pages.

---

## 15. Security

- **Environment & Secret Exclusion**: `.env`, `*.db`, `chroma_db/`, and `test_chroma_db/` are excluded in [.gitignore](.gitignore).
- **No Default Admin Account**: No default administrator account is created automatically on startup. To bootstrap an initial administrator, explicitly set both `ADMIN_USERNAME` and `ADMIN_PASSWORD` (minimum 12 characters, plus optional `ADMIN_EMAIL`) in your environment. Existing admins are never overwritten, and existing non-admin users with the same username are never promoted.
- **Strong JWT & Production Compose Guards**: When `APP_ENV=production`, startup validation rejects default/weak JWT secrets and requires a `SECRET_KEY` of at least 32 characters (generate one with `python -c "import secrets; print(secrets.token_urlsafe(48))"`). `docker-compose.yml` defaults `APP_ENV=production` and uses required-variable syntax (`:?`) for `POSTGRES_PASSWORD` and `SECRET_KEY` so missing secrets prevent insecure deployment.
- **JWT & Admin Protection**: Admin endpoints (`/api/v1/faq/` mutations and `/api/v1/documents/*`) require a valid Bearer JWT verified by `get_current_admin`.
- **Password Hashing**: Uses `bcrypt` in [backend/app/core/security.py](backend/app/core/security.py).
- **Input & Upload Validation**: Pydantic enforces message length limits (`MAX_MESSAGE_LENGTH=2000`), and `/api/v1/documents/ingest` validates file extensions (`.txt`, `.md`, `.markdown`, `.pdf`) and enforces a 5 MB upload cap.
- **Rate Limiting**: Sliding-window rate limiting (`RATE_LIMIT_PER_MINUTE=60`) on `/api/v1/chat/webhook`.

---

## 16. Limitations

- **Deprecated Gemini SDK**: `backend/app/ai/llm_setup.py` uses `google-generativeai`, which emits a `FutureWarning` recommending migration to `google-genai`.
- **First-Run Model Cache**: `DefaultEmbeddingFunction()` (`all-MiniLM-L6-v2` ONNX) requires a one-time ~79 MB download to `~/.cache/chroma/onnx_models/` if not already cached.
- **In-Memory Rate Limiter**: Rate-limit windows reset if the backend process restarts.

---

## 17. Future Improvements

1. Migrate `GeminiClient` from `google-generativeai` to `google-genai`.
2. Add a Document Ingestion panel directly in the React Knowledge Base UI.
3. Capture UI screenshots in `docs/screenshots/`.
4. Use Redis-backed rate limiting for multi-worker production deployments.

---

## 18. Internship Project Information

- **Organization**: Cloud Counselage
- **Role**: AI Intern
- **Project**: AI Support Chatbot

---

## 19. License

No `LICENSE` file is currently present in this repository.
