"""Async variant of GroqClaimChecker for the API layer.

The CLI checks claims one at a time sequentially, which is fine for a
one-off terminal run. A web backend serving concurrent requests -- and
answers with many claims -- benefits from checking all of a single
answer's claims in parallel instead of waiting on each one serially.
This is the actual "scaling" lever: N claims in ~1 round-trip's worth of
wall-clock time instead of N round-trips.
"""

import asyncio
import json
import httpx

from .checker import Verdict, ClaimResult, GROQ_API_URL, _SYSTEM_PROMPT


class AsyncGroqClaimChecker:
    def __init__(self, api_key: str, model: str = "llama-3.3-70b-versatile", timeout: int = 30, max_concurrency: int = 8):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        # Cap concurrent in-flight requests so a long answer doesn't fire off
        # 50 simultaneous calls and blow through rate limits.
        self._semaphore = asyncio.Semaphore(max_concurrency)

    async def check_claims(self, source: str, claims: list[str]) -> list[ClaimResult]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            tasks = [self._check_one(client, source, claim) for claim in claims]
            return await asyncio.gather(*tasks)

    async def _check_one(self, client: httpx.AsyncClient, source: str, claim: str) -> ClaimResult:
        async with self._semaphore:
            user_prompt = f"SOURCE:\n{source}\n\nCLAIM:\n{claim}"
            body = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.0,
                "response_format": {"type": "json_object"},
            }
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
            try:
                resp = await client.post(GROQ_API_URL, headers=headers, json=body)
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
            except (httpx.HTTPError, KeyError, IndexError) as e:
                return ClaimResult(claim=claim, verdict=Verdict.UNVERIFIABLE, reason=f"Verifier request failed: {e}")

            return self._parse(claim, content)

    @staticmethod
    def _parse(claim: str, raw_response: str) -> ClaimResult:
        try:
            parsed = json.loads(raw_response)
            verdict_str = parsed.get("verdict", "UNVERIFIABLE").upper().strip()
            reason = parsed.get("reason", "").strip()
            verdict = Verdict(verdict_str) if verdict_str in Verdict.__members__ else Verdict.UNVERIFIABLE
        except (json.JSONDecodeError, KeyError, ValueError):
            verdict = Verdict.UNVERIFIABLE
            reason = "Could not parse verifier response."
        return ClaimResult(claim=claim, verdict=verdict, reason=reason)
