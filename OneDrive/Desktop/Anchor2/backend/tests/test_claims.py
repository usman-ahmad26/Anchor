import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from hallucination_agent.claims import split_into_claims


def test_basic_sentence_split():
    text = "The Eiffel Tower was built in 1889. It is located in Paris."
    claims = split_into_claims(text)
    assert claims == [
        "The Eiffel Tower was built in 1889.",
        "It is located in Paris.",
    ]


def test_drops_filler_openers():
    text = "Sure, here's what I found. The capital of France is Paris."
    claims = split_into_claims(text)
    assert claims == ["The capital of France is Paris."]


def test_drops_too_short_fragments():
    text = "Yes. The moon orbits the Earth roughly every 27.3 days."
    claims = split_into_claims(text)
    assert claims == ["The moon orbits the Earth roughly every 27.3 days."]


def test_handles_bullet_points():
    text = "- The sun is a star.\n- It is about 4.6 billion years old."
    claims = split_into_claims(text)
    assert claims == ["The sun is a star.", "It is about 4.6 billion years old."]


def test_handles_numbered_list():
    text = "1. Water boils at 100C at sea level.\n2. Ice melts at 0C."
    claims = split_into_claims(text)
    assert claims == ["Water boils at 100C at sea level.", "Ice melts at 0C."]


def test_empty_input():
    assert split_into_claims("") == []
    assert split_into_claims("   ") == []


def test_drops_summary_openers():
    text = "In summary, the project was a success. It shipped on time."
    claims = split_into_claims(text)
    assert claims == ["It shipped on time."]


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
