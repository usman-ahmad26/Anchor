#!/usr/bin/env python3
"""CLI for checking an LLM's answer against a source document for hallucinations.

Usage:
    python -m hallucination_agent.cli --source source.txt --answer answer.txt
    python -m hallucination_agent.cli --source source.txt --answer answer.txt --json out.json
    echo "some source text" | python -m hallucination_agent.cli --answer answer.txt --source -

Requires GROQ_API_KEY to be set in the environment (or passed via --api-key).
"""

import argparse
import os
import sys

from .claims import split_into_claims
from .checker import GroqClaimChecker
from .report import format_terminal_report, to_json, summarize


def main() -> int:
    parser = argparse.ArgumentParser(description="Check LLM output for hallucinations against a source document.")
    parser.add_argument("--source", required=True, help="Path to the source/context document, or '-' for stdin.")
    parser.add_argument("--answer", required=True, help="Path to the LLM's answer to check.")
    parser.add_argument("--api-key", default=None, help="Groq API key (defaults to GROQ_API_KEY env var).")
    parser.add_argument("--model", default="llama-3.3-70b-versatile", help="Groq model to use as the verifier.")
    parser.add_argument("--json", default=None, help="Optional path to also write a JSON report.")
    parser.add_argument("--no-color", action="store_true", help="Disable ANSI colors in terminal output.")
    parser.add_argument("--fail-above", type=float, default=None,
                         help="Exit with code 1 if risk_score exceeds this threshold (0-1). Useful in CI.")
    args = parser.parse_args()

    api_key = args.api_key or os.environ.get("GROQ_API_KEY")
    if not api_key:
        print("Error: no Groq API key found. Set GROQ_API_KEY or pass --api-key.", file=sys.stderr)
        return 2

    source_text = sys.stdin.read() if args.source == "-" else _read_file(args.source)
    answer_text = _read_file(args.answer)

    claims = split_into_claims(answer_text)
    if not claims:
        print("No checkable claims found in the answer text.", file=sys.stderr)
        return 0

    checker = GroqClaimChecker(api_key=api_key, model=args.model)
    results = checker.check_claims(source_text, claims)

    print(format_terminal_report(results, use_color=not args.no_color))

    if args.json:
        with open(args.json, "w") as f:
            f.write(to_json(results))
        print(f"\nJSON report written to {args.json}")

    if args.fail_above is not None:
        risk = summarize(results)["risk_score"]
        if risk > args.fail_above:
            print(f"\nFAILED: risk score {risk:.3f} exceeds threshold {args.fail_above:.3f}", file=sys.stderr)
            return 1

    return 0


def _read_file(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


if __name__ == "__main__":
    sys.exit(main())
