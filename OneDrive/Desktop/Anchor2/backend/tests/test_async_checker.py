import sys
import os
import json
import asyncio
import time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from unittest.mock import AsyncMock, patch, MagicMock
from hallucination_agent.async_checker import AsyncGroqClaimChecker
from hallucination_agent.checker import Verdict


def _fake_response(verdict: str, reason: str, delay: float = 0.05):
    """Simulates a network call that takes some real time, so we can prove
    concurrent execution is actually faster than sequential would be."""
    async def _inner(*args, **kwargs):
        await asyncio.sleep(delay)
        mock_resp = MagicMock()
        mock_resp.raise_for_status = MagicMock()
        mock_resp.json.return_value = {
            "choices": [{"message": {"content": json.dumps({"verdict": verdict, "reason": reason})}}]
        }
        return mock_resp
    return _inner


def test_parallel_checks_are_actually_concurrent():
    """5 claims, each mocked to take 50ms. Sequential would take ~250ms;
    concurrent (up to max_concurrency) should take close to ~50ms."""

    async def run():
        checker = AsyncGroqClaimChecker(api_key="fake", max_concurrency=8)
        claims = [f"claim {i}" for i in range(5)]

        with patch("httpx.AsyncClient.post", new=_fake_response("SUPPORTED", "ok", delay=0.05)):
            start = time.monotonic()
            results = await checker.check_claims("some source", claims)
            elapsed = time.monotonic() - start

        assert len(results) == 5
        assert all(r.verdict == Verdict.SUPPORTED for r in results)
        # Concurrent should be well under the ~250ms sequential would take.
        assert elapsed < 0.2, f"expected concurrent execution, took {elapsed:.3f}s"

    asyncio.run(run())


def test_semaphore_caps_concurrency():
    """With max_concurrency=2 and 6 claims each taking 50ms, execution
    should take roughly 3 batches (~150ms), not all-at-once (~50ms)."""

    async def run():
        checker = AsyncGroqClaimChecker(api_key="fake", max_concurrency=2)
        claims = [f"claim {i}" for i in range(6)]

        with patch("httpx.AsyncClient.post", new=_fake_response("SUPPORTED", "ok", delay=0.05)):
            start = time.monotonic()
            results = await checker.check_claims("some source", claims)
            elapsed = time.monotonic() - start

        assert len(results) == 6
        # 6 claims / 2 concurrency = 3 batches * 50ms = ~150ms, definitely more than one batch (50ms)
        assert elapsed >= 0.12, f"expected throttled execution (~150ms), took {elapsed:.3f}s"

    asyncio.run(run())


def test_handles_individual_claim_failure_gracefully():
    """If one claim's request fails, the others should still succeed --
    a single bad network call shouldn't take down the whole batch."""

    call_count = {"n": 0}

    async def flaky_post(*args, **kwargs):
        call_count["n"] += 1
        if call_count["n"] == 2:
            import httpx
            raise httpx.ConnectError("simulated network failure")
        mock_resp = MagicMock()
        mock_resp.raise_for_status = MagicMock()
        mock_resp.json.return_value = {
            "choices": [{"message": {"content": json.dumps({"verdict": "SUPPORTED", "reason": "ok"})}}]
        }
        return mock_resp

    async def run():
        checker = AsyncGroqClaimChecker(api_key="fake", max_concurrency=1)  # force sequential order
        claims = ["claim A", "claim B", "claim C"]
        with patch("httpx.AsyncClient.post", new=flaky_post):
            results = await checker.check_claims("source", claims)
        return results

    results = asyncio.run(run())
    assert len(results) == 3
    # The failed one should be UNVERIFIABLE with an informative reason, not a crash.
    assert results[1].verdict == Verdict.UNVERIFIABLE
    assert "failed" in results[1].reason.lower()
    # The other two should have succeeded normally.
    assert results[0].verdict == Verdict.SUPPORTED
    assert results[2].verdict == Verdict.SUPPORTED


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    passed, failed = 0, 0
    for t in tests:
        try:
            t()
            print(f"PASS  {t.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"FAIL  {t.__name__}: {e}")
            failed += 1
        except Exception as e:
            print(f"ERROR {t.__name__}: {type(e).__name__}: {e}")
            failed += 1
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
