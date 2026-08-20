# Document Vault — Frontend

A small, static TypeScript frontend for the AI Document Vault & Analyzer API.
No framework — plain TypeScript compiled to native ES modules, plain HTML,
plain CSS. This is a deliberate addition on top of the original
implementation plan (which specified a CLI-only interface); the plan's
"no framework" spirit is kept by avoiding React/Next.js/Streamlit.

## What it does

- Lists documents in a "ledger" view.
- Uploads a new PDF/TXT file and shows the resulting AI-generated title,
  summary, category, and keywords.
- Views full details of a document.
- Downloads the original file.
- Replaces (updates) a document's file.
- Deletes a document.
- Lets you point it at any running instance of the API (local or
  deployed) via the "Vault address" field, stored in the browser only.

## Setup

```bash
cd frontend
npm install
npm run build
```

This compiles `src/*.ts` to `dist/*.js` using `tsc`. No bundler is used —
the browser loads native ES modules directly.

## Running it

Serve the folder with any static file server, for example:

```bash
npm run serve
# or: npx serve .
```

Then open the printed URL (e.g. `http://127.0.0.1:5173`).

During development, rebuild automatically with:

```bash
npm run watch
```

## Connecting to the backend

The frontend defaults to `http://127.0.0.1:8000`. Change the "Vault
address" field in the header to point at a different backend (for
example your Render deployment URL); it is remembered in the browser's
local storage.

The backend must allow the frontend's origin via CORS. Set
`FRONTEND_ORIGINS` in the backend's `.env` (comma-separated), for example:

```env
FRONTEND_ORIGINS=http://127.0.0.1:5173,https://your-frontend.example.com
```

It defaults to `*` (any origin), which is fine for local development.

## Structure

```text
frontend/
├── index.html        Page shell
├── style.css          Theme (olive / black / brass ledger design)
├── src/
│   ├── types.ts        Shared types mirroring the API's document shape
│   ├── api.ts           Typed fetch client for the FastAPI backend
│   └── main.ts           DOM rendering and event wiring
├── dist/               Compiled output (generated, not committed)
├── package.json
└── tsconfig.json
```

## Notes

- No authentication — matches the backend, which has none.
- No build tool beyond `tsc`. Kept intentionally small.
