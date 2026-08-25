import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from hallucination_agent.checker import ClaimResult, Verdict
from hallucination_agent.report import summarize, format_terminal_report, to_json
import json


def _mk(verdict):
    return ClaimResult(claim="x", verdict=verdict, reason="r")


def test_summarize_all_supported_zero_risk():
    results = [_mk(Verdict.SUPPORTED)] * 5
    summary = summarize(results)
    assert summary["supported"] == 5
    assert summary["risk_score"] == 0.0


def test_summarize_all_contradicted_max_risk():
    results = [_mk(Verdict.CONTRADICTED)] * 4
    summary = summarize(results)
    assert summary["risk_score"] == 1.0


def test_summarize_mixed_risk_score():
    # 1 contradicted + 1 unverifiable out of 4 -> (1 + 0.5)/4 = 0.375
    results = [_mk(Verdict.SUPPORTED), _mk(Verdict.SUPPORTED), _mk(Verdict.CONTRADICTED), _mk(Verdict.UNVERIFIABLE)]
    summary = summarize(results)
    assert summary["risk_score"] == 0.375


def test_summarize_empty():
    summary = summarize([])
    assert summary["total"] == 0
    assert summary["risk_score"] == 0.0


def test_terminal_report_contains_all_claims():
    results = [
        ClaimResult(claim="Claim A", verdict=Verdict.SUPPORTED, reason="Good"),
        ClaimResult(claim="Claim B", verdict=Verdict.CONTRADICTED, reason="Bad"),
    ]
    report = format_terminal_report(results, use_color=False)
    assert "Claim A" in report
    assert "Claim B" in report
    assert "SUPPORTED" in report
    assert "CONTRADICTED" in report


def test_json_export_roundtrips():
    results = [ClaimResult(claim="Claim A", verdict=Verdict.SUPPORTED, reason="Good")]
    parsed = json.loads(to_json(results))
    assert parsed["summary"]["supported"] == 1
    assert parsed["claims"][0]["claim"] == "Claim A"
    assert parsed["claims"][0]["verdict"] == "SUPPORTED"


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
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
