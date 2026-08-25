import sys
import os
from unittest.mock import patch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from hallucination_agent.checker import GroqClaimChecker, Verdict, ClaimResult


def test_parse_supported_response():
    result = GroqClaimChecker._parse_response(
        "The sky is blue.",
        '{"verdict": "SUPPORTED", "reason": "Source confirms this directly."}',
    )
    assert result.verdict == Verdict.SUPPORTED
    assert result.reason == "Source confirms this directly."
    assert result.claim == "The sky is blue."


def test_parse_contradicted_response():
    result = GroqClaimChecker._parse_response(
        "Paris is the capital of Germany.",
        '{"verdict": "CONTRADICTED", "reason": "Source says Paris is in France."}',
    )
    assert result.verdict == Verdict.CONTRADICTED


def test_parse_lowercase_verdict():
    # LLMs don't always respect casing instructions -- must handle it.
    result = GroqClaimChecker._parse_response(
        "Some claim.", '{"verdict": "supported", "reason": "ok"}'
    )
    assert result.verdict == Verdict.SUPPORTED


def test_parse_malformed_json_falls_back_to_unverifiable():
    result = GroqClaimChecker._parse_response("Some claim.", "not valid json at all")
    assert result.verdict == Verdict.UNVERIFIABLE
    assert "Could not parse" in result.reason


def test_parse_unknown_verdict_string_falls_back():
    result = GroqClaimChecker._parse_response(
        "Some claim.", '{"verdict": "MAYBE_TRUE_IDK", "reason": "unsure"}'
    )
    assert result.verdict == Verdict.UNVERIFIABLE


def test_check_claim_with_mocked_api():
    checker = GroqClaimChecker(api_key="fake-key-for-test")
    with patch.object(
        GroqClaimChecker, "_call_groq",
        return_value='{"verdict": "SUPPORTED", "reason": "Directly stated."}',
    ):
        result = checker.check_claim(
            source="The Eiffel Tower was completed in 1889.",
            claim="The Eiffel Tower was completed in 1889.",
        )
    assert result.verdict == Verdict.SUPPORTED
    assert isinstance(result, ClaimResult)


def test_check_claims_batch_with_mocked_api():
    checker = GroqClaimChecker(api_key="fake-key-for-test")
    responses = [
        '{"verdict": "SUPPORTED", "reason": "a"}',
        '{"verdict": "CONTRADICTED", "reason": "b"}',
        '{"verdict": "UNVERIFIABLE", "reason": "c"}',
    ]
    with patch.object(GroqClaimChecker, "_call_groq", side_effect=responses):
        results = checker.check_claims("some source", ["claim1", "claim2", "claim3"])
    assert [r.verdict for r in results] == [
        Verdict.SUPPORTED, Verdict.CONTRADICTED, Verdict.UNVERIFIABLE
    ]
    assert len(results) == 3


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
