"""Checks individual claims against a source document using an LLM as the
verifier. This is "grounded" checking -- it answers "is this claim actually
supported by the provided source text?", not "is this claim true in general."

That distinction matters: a claim can be true in the world but still count
as a hallucination here if the source document never said it -- which is
exactly the failure mode you want caught when an LLM is supposed to be
answering from a specific document, retrieved context, etc.
"""

from dataclasses import dataclass
from enum import Enum
import json
import requests


class Verdict(str, Enum):
    SUPPORTED = "SUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    UNVERIFIABLE = "UNVERIFIABLE"  # source doesn't address this claim either way


@dataclass
class ClaimResult:
    claim: str
    verdict: Verdict
    reason: str


GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

_SYSTEM_PROMPT = """You are a strict fact-checking verifier. You will be given a SOURCE \
document and a single CLAIM. Your only job is to decide whether the SOURCE \
supports the CLAIM.

Respond with ONLY a JSON object, no other text, in exactly this shape:
{"verdict": "SUPPORTED" | "CONTRADICTED" | "UNVERIFIABLE", "reason": "<one short sentence>"}

Rules:
- SUPPORTED: the source directly states or clearly implies the claim.
- CONTRADICTED: the source states something that conflicts with the claim.
- UNVERIFIABLE: the source simply doesn't mention anything relevant to the claim \
(this is NOT the same as false -- it means the source is silent on it).
- Judge only against the SOURCE text given. Do not use outside/world knowledge to \
mark something SUPPORTED -- only the source counts as evidence.
"""


class GroqClaimChecker:
    def __init__(self, api_key: str, model: str = "llama-3.3-70b-versatile", timeout: int = 30):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def check_claim(self, source: str, claim: str) -> ClaimResult:
        user_prompt = f"SOURCE:\n{source}\n\nCLAIM:\n{claim}"
        response = self._call_groq(_SYSTEM_PROMPT, user_prompt)
        return self._parse_response(claim, response)

    def check_claims(self, source: str, claims: list[str]) -> list[ClaimResult]:
        return [self.check_claim(source, claim) for claim in claims]

    def _call_groq(self, system_prompt: str, user_prompt: str) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.0,  # deterministic -- this is a verifier, not a creative task
            "response_format": {"type": "json_object"},
        }
        resp = requests.post(GROQ_API_URL, headers=headers, json=body, timeout=self.timeout)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]

    @staticmethod
    def _parse_response(claim: str, raw_response: str) -> ClaimResult:
        try:
            parsed = json.loads(raw_response)
            verdict_str = parsed.get("verdict", "UNVERIFIABLE").upper().strip()
            reason = parsed.get("reason", "").strip()
            verdict = Verdict(verdict_str) if verdict_str in Verdict.__members__ else Verdict.UNVERIFIABLE
        except (json.JSONDecodeError, KeyError, ValueError):
            verdict = Verdict.UNVERIFIABLE
            reason = "Could not parse verifier response."
        return ClaimResult(claim=claim, verdict=verdict, reason=reason)
