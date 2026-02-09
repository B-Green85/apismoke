"""Output formatting for human-readable and JSON modes."""

from __future__ import annotations

import json
from typing import Any


def format_human(results: list[dict[str, Any]]) -> str:
    """Format results as a human-readable summary."""
    lines: list[str] = []
    for r in results:
        status = "PASS" if r["passed"] else "FAIL"
        duration = r.get("duration_s", 0)
        lines.append(f"  [{status}] {r['name']} ({duration:.3f}s)")

        for check in r["checks"]:
            mark = "+" if check["passed"] else "-"
            lines.append(f"    {mark} {check['check']}: {check['detail']}")

        if "error" in r:
            lines.append(f"    ! error: {r['error']}")

    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    failed = total - passed
    overall = "PASS" if failed == 0 else "FAIL"

    lines.append("")
    lines.append(f"  {overall}: {passed}/{total} passed, {failed} failed")

    return "\n".join(lines)


def format_json(results: list[dict[str, Any]]) -> str:
    """Format results as deterministic JSON output."""
    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    failed = total - passed

    output = {
        "passed": failed == 0,
        "total": total,
        "passed_count": passed,
        "failed_count": failed,
        "results": results,
    }

    return json.dumps(output, indent=2, sort_keys=False)
