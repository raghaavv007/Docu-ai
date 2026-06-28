# Construction RAG (Docu-ai)

RAG-based document intelligence for construction companies. Upload invoices, agreements, POCs, and other project documents — then ask questions and get cited answers.

## Architecture

```
Next.js frontend  →  FastAPI (Python)  →  Supabase (Postgres + pgvector)
```

## Prerequisites

- Python 3.11+
- Node.js 20+
- A [Supabase](https://supabase.com) project (free tier is fine)
- API keys: [OpenAI](https://platform.openai.com) (embeddings), [Anthropic](https://console.anthropic.com) (answers)

## Step 1 — Supabase setup

1. Create a project at [supabase.com](https://supabase.com).
2. Open **SQL Editor** → **New query**.
3. Paste and run the contents of [`supabase/migrations/001_initial_schema.sql`](supabase/migrations/001_initial_schema.sql).
4. From **Project Settings → API**, copy:
   - Project URL → `SUPABASE_URL`
   - `service_role` key → `SUPABASE_SERVICE_KEY` (backend only — never expose in the frontend)

## Step 2 — Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                # fill in your keys
uvicorn main:app --reload --port 8000
```

Verify: open [http://localhost:8000/health](http://localhost:8000/health) — should return `{"status":"ok"}`.

API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

## Step 3 — Frontend

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

## Quick test

1. Upload a PDF or DOCX via the UI (or `POST /documents/upload` in Swagger).
2. Ask a question about the document content.
3. Confirm the answer includes source citations (document name + page).

## Project structure

| Path | Purpose |
|------|---------|
| `backend/services/document_processor.py` | Extract → chunk → embed → store |
| `backend/services/rag.py` | Embed query → retrieve → generate answer |
| `backend/routers/` | Upload, list, delete, query endpoints |
| `supabase/migrations/` | Database schema and `match_chunks` RPC |
| `frontend/app/components/docu-ai-app.tsx` | Upload UI + chat |

## Environment variables

**Backend** (`backend/.env`):

| Variable | Purpose |
|----------|---------|
| `OPENAI_API_KEY` | Embeddings (`text-embedding-3-small`) |
| `ANTHROPIC_API_KEY` | Answer generation (Claude) |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_SERVICE_KEY` | Backend DB access |

**Frontend** (`frontend/.env.local`):

| Variable | Purpose |
|----------|---------|
| `NEXT_PUBLIC_API_URL` | FastAPI URL (default `http://localhost:8000`) |

## What's next (Phase 2)

- Better PDF extraction (tables → markdown via Docling or Unstructured)
- Reranking retrieved chunks for higher precision
- Document type tagging (invoice / agreement / POC)
- Auth + multi-tenant isolation per company
