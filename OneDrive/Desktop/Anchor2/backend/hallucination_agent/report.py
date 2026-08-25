"""Turns a list of ClaimResult objects into human-readable output."""

import json
from .checker import ClaimResult, Verdict

# ANSI colors -- kept minimal and disabled automatically if not a real terminal.
_RED = "\033[91m"
_GREEN = "\033[92m"
_YELLOW = "\033[93m"
_RESET = "\033[0m"
_BOLD = "\033[1m"

_VERDICT_COLOR = {
    Verdict.SUPPORTED: _GREEN,
    Verdict.CONTRADICTED: _RED,
    Verdict.UNVERIFIABLE: _YELLOW,
}

_VERDICT_SYMBOL = {
    Verdict.SUPPORTED: "[OK]",
    Verdict.CONTRADICTED: "[XX]",
    Verdict.UNVERIFIABLE: "[??]",
}


def summarize(results: list[ClaimResult]) -> dict:
    """Returns counts + an overall hallucination risk score (0-1, higher = worse)."""
    total = len(results)
    if total == 0:
        return {"total": 0, "supported": 0, "contradicted": 0, "unverifiable": 0, "risk_score": 0.0}

    counts = {v: 0 for v in Verdict}
    for r in results:
        counts[r.verdict] += 1

    # Contradicted claims are the clearest hallucination signal; unverifiable
    # claims are a softer, partial signal (the model may be improvising, but
    # it isn't necessarily wrong -- just unsupported by the given source).
    risk_score = (counts[Verdict.CONTRADICTED] + 0.5 * counts[Verdict.UNVERIFIABLE]) / total

    return {
        "total": total,
        "supported": counts[Verdict.SUPPORTED],
        "contradicted": counts[Verdict.CONTRADICTED],
        "unverifiable": counts[Verdict.UNVERIFIABLE],
        "risk_score": round(risk_score, 3),
    }


def format_terminal_report(results: list[ClaimResult], use_color: bool = True) -> str:
    lines = []
    summary = summarize(results)

    lines.append(f"{_BOLD}Hallucination Check Report{_RESET}" if use_color else "Hallucination Check Report")
    lines.append("=" * 40)

    for r in results:
        symbol = _VERDICT_SYMBOL[r.verdict]
        color = _VERDICT_COLOR[r.verdict] if use_color else ""
        reset = _RESET if use_color else ""
        lines.append(f"{color}{symbol} {r.verdict.value:<13}{reset} {r.claim}")
        if r.reason:
            lines.append(f"       -> {r.reason}")

    lines.append("-" * 40)
    lines.append(
        f"Total: {summary['total']}  "
        f"Supported: {summary['supported']}  "
        f"Contradicted: {summary['contradicted']}  "
        f"Unverifiable: {summary['unverifiable']}"
    )
    risk_pct = summary["risk_score"] * 100
    lines.append(f"Hallucination risk score: {risk_pct:.1f}%")

    return "\n".join(lines)


def to_json(results: list[ClaimResult]) -> str:
    payload = {
        "summary": summarize(results),
        "claims": [
            {"claim": r.claim, "verdict": r.verdict.value, "reason": r.reason}
            for r in results
        ],
    }
    return json.dumps(payload, indent=2)
