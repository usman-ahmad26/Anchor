import sys
import os
import json
from unittest.mock import patch, MagicMock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from hallucination_agent.claims import split_into_claims
from hallucination_agent.checker import GroqClaimChecker, Verdict


def _fake_groq_response(verdict: str, reason: str):
    """Builds a fake requests.Response-like object matching Groq's real API shape."""
    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.return_value = {
        "choices": [
            {"message": {"content": json.dumps({"verdict": verdict, "reason": reason})}}
        ]
    }
    return mock_resp


def test_full_pipeline_source_to_report():
    """Simulates: LLM answer -> split into claims -> check each against source
    -> build report. Mocks only the actual HTTP call to Groq, everything else
    (claim splitting, parsing, aggregation, formatting) runs for real."""

    source = (
        "The Great Wall of China was built over many centuries, starting as "
        "early as the 7th century BC. It stretches over 13,000 miles. It was "
        "primarily built to protect Chinese states from invasions."
    )

    llm_answer = (
        "The Great Wall of China stretches over 13,000 miles. "
        "It was built entirely in the 3rd century BC by the Ming dynasty. "
        "It was built to protect against invasions."
    )

    claims = split_into_claims(llm_answer)
    assert len(claims) == 3

    # Fake verifier responses: claim 1 true, claim 2 contradicted (wrong dynasty
    # AND wrong century per source), claim 3 supported.
    fake_responses = [
        _fake_groq_response("SUPPORTED", "Source confirms the 13,000 mile length."),
        _fake_groq_response("CONTRADICTED", "Source says 7th century BC, not 3rd century BC, and doesn't mention Ming dynasty."),
        _fake_groq_response("SUPPORTED", "Source confirms it protected against invasions."),
    ]

    checker = GroqClaimChecker(api_key="fake-key")
    with patch("requests.post", side_effect=fake_responses):
        results = checker.check_claims(source, claims)

    assert results[0].verdict == Verdict.SUPPORTED
    assert results[1].verdict == Verdict.CONTRADICTED
    assert results[2].verdict == Verdict.SUPPORTED

    from hallucination_agent.report import summarize, format_terminal_report
    summary = summarize(results)
    assert summary["contradicted"] == 1
    assert summary["supported"] == 2
    assert summary["risk_score"] == round(1 / 3, 3)

    report_text = format_terminal_report(results, use_color=False)
    assert "CONTRADICTED" in report_text
    assert "13,000 miles" in report_text  # supported claim shows up
    assert "Ming dynasty" in report_text  # the contradicted claim's own text shows up (that's correct -- it's what's being checked)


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
