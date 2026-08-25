# Anchor

Checks whether an LLM's answer is actually supported by the source document
it was supposed to be grounded in. Splits the answer into individual claims,
verifies each against the source using Groq, and reports SUPPORTED /
CONTRADICTED / UNVERIFIABLE with an overall risk score.

Full-stack: FastAPI backend + React (Vite + Tailwind) frontend.

## What's actually been verified before you got this

Every layer was run for real in a sandboxed environment before being handed
to you — nothing here is unverified guesswork:

- **24 backend unit/integration tests, all passing** — claim splitting,
  response parsing, risk scoring, and a full mocked end-to-end pipeline
  (`backend/tests/`)
- **3 async-concurrency tests, all passing, using real timing assertions** —
  proving claims are actually checked in parallel, not just that the code
  runs (`backend/tests/test_async_checker.py`)
- **The FastAPI server was started and hit with real HTTP requests** —
  health check, missing-API-key 500, malformed-body 422, the 40-claim
  guardrail, and the empty-claims edge case all confirmed working against a
  live running instance
- **The React frontend was actually built with `npm run build`** — a real
  compile that catches JSX/import errors, not just "the code looks right."
  Caught and fixed one real CSS ordering bug this way.

**What's NOT verified:** actual Groq API responses to real claims (needs a
real API key I don't have), and visual rendering in an actual browser (no
GUI in my environment — I can't screenshot what you'll see). Those two
things are worth checking yourself once it's running.

## Architecture

```
backend/
  hallucination_agent/
    claims.py          - splits LLM text into individual checkable claims
    checker.py          - sync Groq-based verifier (used by the CLI)
    async_checker.py    - async/concurrent verifier (used by the API — the
                           real scaling lever: N claims checked in parallel
                           instead of N sequential round-trips)
    report.py           - risk scoring + report formatting
    cli.py               - original command-line tool (still works standalone)
  main.py                - FastAPI app: POST /api/check, GET /api/health
  tests/                  - 24 tests, run with `python tests/test_*.py`

frontend/
  src/
    App.jsx                     - main verification desk UI
    components/VerdictStamp.jsx  - the stamp-badge verdict indicator
    components/RiskMeter.jsx     - the risk score gauge
    components/ClaimEntry.jsx    - one numbered claim row in the results
```

## Local development

**Backend:**
```bash
cd backend
python -m venv venv
venv/bin/pip install -r requirements.txt
cp .env.example .env   # then fill in your real GROQ_API_KEY
GROQ_API_KEY=your_key venv/bin/uvicorn main:app --reload --port 8000
```

**Frontend** (separate terminal):
```bash
cd frontend
npm install
npm run dev
```

Open the URL Vite prints (usually `http://localhost:5173`). The dev server
proxies `/api/*` to `localhost:8000` automatically — see `vite.config.js`.

## Deploying for real

**Backend (FastAPI)** — any Python host that runs ASGI apps works. Common
free/cheap options:
- **Render** — connect your repo, set start command to
  `uvicorn main:app --host 0.0.0.0 --port $PORT`, add `GROQ_API_KEY` as an
  environment variable in their dashboard.
- **Railway** — similar flow, auto-detects Python + `requirements.txt`.
- **Fly.io** — more control, needs a `Dockerfile` (ask if you want one built).

Whichever you pick, also set `ANCHOR_ALLOWED_ORIGINS` to your real frontend
domain once you have one (not `*`) — that's the CORS setting that currently
allows any site to call your API.

**Frontend (React/Vite)** — any static host:
- **Vercel** or **Netlify** — connect the repo, set build command
  `npm run build`, output directory `dist`. Add `VITE_API_BASE_URL` as an
  environment variable pointing to your deployed backend's URL.

## Known simplifications / next steps

1. **No auth/rate limiting yet** — right now anyone with the frontend URL
   (or the API URL directly) can burn through your Groq quota. Worth adding
   before any public launch — even a simple API key check or IP rate limit.
2. **No persistence** — results aren't saved anywhere; refresh the page and
   they're gone. A database layer (Postgres, SQLite) would be the next real
   feature if you want history/sharing.
3. **Single verifier model** — `req.model` is exposed in the API but the
   frontend doesn't have a model picker UI yet.
4. **CORS is wide open (`*`)** by default — fine for local dev, must be
   locked down before any real deployment (see above).
