"""Anchor API -- checks LLM-generated claims against a source document.

Run locally:
    uvicorn main:app --reload --port 8000

Requires GROQ_API_KEY in the environment.
"""

import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from hallucination_agent.claims import split_into_claims
from hallucination_agent.async_checker import AsyncGroqClaimChecker
from hallucination_agent.report import summarize
from hallucination_agent.checker import ClaimResult


MAX_SOURCE_CHARS = 20_000
MAX_ANSWER_CHARS = 8_000
MAX_CLAIMS_PER_REQUEST = 40  # guardrail so one request can't fan out unbounded API calls


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fail fast and loud on startup if misconfigured, rather than on the
    # first request a real user makes.
    if not os.environ.get("GROQ_API_KEY"):
        print("WARNING: GROQ_API_KEY is not set. /api/check will return 500 until it is.")
    yield


app = FastAPI(
    title="Anchor API",
    description="Checks whether LLM-generated claims are actually supported by a source document.",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS: permissive for local dev. Tighten allow_origins to your real
# frontend domain(s) before deploying to production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("ANCHOR_ALLOWED_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


class CheckRequest(BaseModel):
    source: str = Field(..., min_length=1, max_length=MAX_SOURCE_CHARS, description="The source/context document.")
    answer: str = Field(..., min_length=1, max_length=MAX_ANSWER_CHARS, description="The LLM answer to check.")
    model: str = Field(default="llama-3.3-70b-versatile", description="Groq model to use as verifier.")


class ClaimResultOut(BaseModel):
    claim: str
    verdict: str
    reason: str


class CheckResponse(BaseModel):
    claims: list[ClaimResultOut]
    summary: dict
    elapsed_seconds: float


class HealthResponse(BaseModel):
    status: str
    groq_key_configured: bool


@app.get("/api/health", response_model=HealthResponse)
async def health():
    return HealthResponse(status="ok", groq_key_configured=bool(os.environ.get("GROQ_API_KEY")))


@app.post("/api/check", response_model=CheckResponse)
async def check(req: CheckRequest):
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="Server is not configured with a Groq API key.")

    claims = split_into_claims(req.answer)
    if not claims:
        return CheckResponse(claims=[], summary=summarize([]), elapsed_seconds=0.0)

    if len(claims) > MAX_CLAIMS_PER_REQUEST:
        raise HTTPException(
            status_code=422,
            detail=f"Answer produced {len(claims)} claims, exceeding the {MAX_CLAIMS_PER_REQUEST} limit per request. Split it into smaller chunks.",
        )

    checker = AsyncGroqClaimChecker(api_key=api_key, model=req.model)

    start = time.monotonic()
    try:
        results: list[ClaimResult] = await checker.check_claims(req.source, claims)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Verifier backend error: {e}")
    elapsed = time.monotonic() - start

    return CheckResponse(
        claims=[ClaimResultOut(claim=r.claim, verdict=r.verdict.value, reason=r.reason) for r in results],
        summary=summarize(results),
        elapsed_seconds=round(elapsed, 3),
    )
