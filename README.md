# AI Document Vault & Analyzer

A small, educational document management application that lets you upload
PDF/TXT files, automatically analyzes them with AI (title, summary,
category, keywords), stores them, and lets you list, view, download,
update, and delete them — all through a Python CLI.

## Project Overview

You upload a document through the CLI. FastAPI validates it (locally and
via a Supabase Edge Function), stores the file in Supabase Storage,
extracts its text, sends the text to Groq (`openai/gpt-oss-120b`) for
analysis, and saves the resulting metadata in Supabase PostgreSQL.

## Architecture

```text
Python CLI  ->  FastAPI  ->  Edge Function (validate-file)
                   |               |
                   v               v
             Supabase Storage   (validation only)
                   |
                   v
             Text Extraction (pypdf / plain text)
                   |
                   v
             Groq API (openai/gpt-oss-120b)
                   |
                   v
             Supabase PostgreSQL (documents table)
```

Every upload/update goes through this exact sequence: basic checks ->
Edge Function validation -> Storage upload -> text extraction -> AI
analysis -> database write.

## Technologies

- Python
- FastAPI
- Supabase (PostgreSQL, Storage, Edge Functions)
- Groq API with `openai/gpt-oss-120b`
- Deno / TypeScript (Edge Function runtime)
- Render (deployment)

## Setup

### 1. Local Setup

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Fill in `.env` with your real values (see below).

### 2. Supabase Setup

1. Create a project at https://supabase.com.
2. Get your **Project URL** and an API key (the `service_role` key is
   simplest for this educational project since the backend uploads,
   downloads, and deletes files directly; do not expose this key to
   end users).
3. Open the SQL Editor and run `supabase/schema.sql` — it creates the
   `documents` table and the `documents` Storage bucket.
   (Alternatively create the bucket manually in the Storage tab.)
4. Deploy the `validate-file` Edge Function (see below) and copy its URL.
5. Put the URL, project URL, and key into `.env`.

### 3. Groq Setup

1. Create an API key at https://console.groq.com.
2. Set:
   ```env
   GROQ_API_KEY=your-key
   GROQ_MODEL=openai/gpt-oss-120b
   ```

## Environment Variables

| Variable | Purpose |
|---|---|
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_KEY` | Supabase API key used by the backend |
| `GROQ_API_KEY` | Groq API key |
| `GROQ_MODEL` | Groq model id (`openai/gpt-oss-120b`) |
| `SUPABASE_VALIDATE_FUNCTION_URL` | Deployed URL of the `validate-file` Edge Function |
| `API_BASE_URL` | Base URL the CLI uses to reach the FastAPI backend |
| `FRONTEND_ORIGINS` | Comma-separated origins allowed to call the API from a browser (CORS). Defaults to `*` |
| `MAX_TEXT_LENGTH` | Max characters of extracted text sent to Groq (default 30000) |
| `MAX_FILE_SIZE` | Max upload size in bytes (default 10485760 / 10 MB) |

Never commit `.env`. Never hardcode `SUPABASE_KEY` or `GROQ_API_KEY`.

## Running the Backend

```bash
uvicorn app.main:app --reload
```

Verify: http://127.0.0.1:8000/health -> `{"status": "ok"}`
Interactive API docs: http://127.0.0.1:8000/docs

## Running the CLI

```bash
python -m app.cli
```

Set `API_BASE_URL` in `.env` to point at your running backend
(local or the deployed Render URL).

## Running the Frontend

A small static TypeScript frontend lives in `frontend/`. This is an
addition beyond the original implementation plan (which specified a
CLI-only interface); no framework is used, only plain TypeScript, HTML,
and CSS.

```bash
cd frontend
npm install
npm run build
npm run serve
```

Open the printed URL and set the "Vault address" field to your backend's
URL if it isn't running at the default `http://127.0.0.1:8000`. See
`frontend/README.md` for details, including the `FRONTEND_ORIGINS` CORS
setting required on the backend.

## Edge Function Deployment

```bash
supabase login
supabase projects list
supabase link --project-ref YOUR_PROJECT_REF
supabase functions deploy validate-file
```

Copy the deployed function URL into `SUPABASE_VALIDATE_FUNCTION_URL`
(both locally and in Render). If your CLI version differs, use its
current equivalent commands.

## Render Deployment

1. Push this repository to GitHub.
2. Create a new **Web Service** on Render, pointing at the repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Add all environment variables from `.env.example` in Render's
   dashboard (never upload `.env` itself).
6. Deploy.
7. Test `https://YOUR-SERVICE.onrender.com/health`.
8. Test an upload, either via `/docs` or by pointing the CLI's
   `API_BASE_URL` at the deployed service.

## API Endpoints

```text
GET    /health
POST   /documents/upload
GET    /documents
GET    /documents/{document_id}
GET    /documents/{document_id}/download
PUT    /documents/{document_id}
DELETE /documents/{document_id}
```

## Limitations

- Only PDF and TXT files are supported (no DOCX/XLSX/PPTX/images).
- No OCR — scanned/image-only PDFs will fail text extraction.
- No authentication or user accounts — this is a single-tenant,
  educational project.
- CLI-based interface only, no web frontend.
- Extracted text sent to the AI model is truncated to
  `MAX_TEXT_LENGTH` characters (default 30,000).
- Render's free tier spins down on inactivity, so the first request
  after idling may be slow.
