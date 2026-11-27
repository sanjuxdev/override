import re
from typing import Any

# Matches numbers like 100, 4,800, 1,24,500, 40.5, -2 (ignores numbers inside IDs like SHP-1001 or CU-450)
_NUMBER_RE = re.compile(r"(?<![A-Za-z0-9_-])(\d[\d,]*(?:\.\d+)?)(?![A-Za-z0-9_-])")


def _normalize_number(raw: str) -> float:
    return float(raw.replace(",", ""))


def extract_numbers_from_text(text: str) -> list[tuple[str, float]]:
    return [(m.group(1), _normalize_number(m.group(1))) for m in _NUMBER_RE.finditer(text)]


def collect_allowed_numbers(obj: Any, out: set[float] | None = None) -> set[float]:
    if out is None:
        out = set()
    if isinstance(obj, bool):
        return out
    if isinstance(obj, (int, float)):
        out.add(float(obj))
    elif isinstance(obj, dict):
        for v in obj.values():
            collect_allowed_numbers(v, out)
    elif isinstance(obj, (list, tuple)):
        for item in obj:
            collect_allowed_numbers(item, out)
    elif isinstance(obj, str):
        for _, val in extract_numbers_from_text(obj):
            out.add(val)
    return out


def check_explanation_numbers(
    prose: str,
    tool_results: list[Any],
    plan_result: dict[str, Any] | None = None,
) -> tuple[bool, list[str]]:
    """
    Verify every numeral in model prose appears in the run's tool results or plan result.
    Returns (True, []) if grounded, or (False, offending_figures) if ungrounded.
    """
    allowed: set[float] = set()
    for res in tool_results:
        collect_allowed_numbers(res, allowed)
    if plan_result is not None:
        collect_allowed_numbers(plan_result, allowed)

    # Also allow relaxation delta (required - current) if relaxations exist
    if plan_result is not None:
        for rel in plan_result.get("relaxations", []):
            req = rel.get("required_value")
            cur = rel.get("current_value")
            if isinstance(req, (int, float)) and isinstance(cur, (int, float)):
                allowed.add(float(req - cur))

    offending: list[str] = []
    for raw, val in extract_numbers_from_text(prose):
        if val not in allowed:
            offending.append(raw)

    return (len(offending) == 0, offending)
