"""HTTP request execution and result collection."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any


def run_checks(
    base_url: str,
    endpoints: list[dict[str, Any]],
    timeout: float,
    bearer_token: str | None = None,
) -> list[dict[str, Any]]:
    """Run smoke checks against each endpoint sequentially.

    Returns a list of result dicts in the same order as endpoints.
    """
    results: list[dict[str, Any]] = []
    for ep in endpoints:
        result = _check_endpoint(base_url, ep, timeout, bearer_token)
        results.append(result)
    return results


def _check_endpoint(
    base_url: str,
    endpoint: dict[str, Any],
    timeout: float,
    bearer_token: str | None,
) -> dict[str, Any]:
    """Execute a single endpoint check and return the result dict."""
    path = endpoint["path"]
    if not path.startswith("/"):
        path = "/" + path
    url = base_url + path

    name = endpoint.get("name", path)
    expected_status = endpoint.get("expected_status", 200)
    expect_json_keys = endpoint.get("expect_json_keys")

    result: dict[str, Any] = {
        "name": name,
        "url": url,
        "expected_status": expected_status,
        "passed": False,
        "checks": [],
    }

    req = urllib.request.Request(url, method="GET")
    if bearer_token:
        req.add_header("Authorization", f"Bearer {bearer_token}")

    start = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            actual_status = resp.status
            body = resp.read()
            duration = time.monotonic() - start
    except urllib.error.HTTPError as e:
        duration = time.monotonic() - start
        actual_status = e.code
        body = e.read()
    except (urllib.error.URLError, OSError, TimeoutError) as e:
        duration = time.monotonic() - start
        result["duration_s"] = round(duration, 4)
        result["actual_status"] = None
        result["error"] = str(e)
        result["checks"].append(
            {"check": "connection", "passed": False, "detail": str(e)}
        )
        return result

    result["duration_s"] = round(duration, 4)
    result["actual_status"] = actual_status

    # Check: status code
    status_ok = actual_status == expected_status
    result["checks"].append({
        "check": "status_code",
        "passed": status_ok,
        "detail": f"expected {expected_status}, got {actual_status}",
    })

    # Check: JSON key assertions
    if expect_json_keys is not None:
        _check_json_keys(result, body, expect_json_keys)

    result["passed"] = all(c["passed"] for c in result["checks"])
    return result


def _check_json_keys(
    result: dict[str, Any],
    body: bytes,
    expected_keys: list[str],
) -> None:
    """Check that the response body is JSON and contains expected top-level keys."""
    try:
        data = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        result["checks"].append({
            "check": "json_parse",
            "passed": False,
            "detail": "Response body is not valid JSON",
        })
        return

    if not isinstance(data, dict):
        result["checks"].append({
            "check": "json_parse",
            "passed": False,
            "detail": "Response JSON is not an object",
        })
        return

    for key in expected_keys:
        found = key in data
        result["checks"].append({
            "check": f"json_key:{key}",
            "passed": found,
            "detail": f"key '{key}' {'found' if found else 'missing'}",
        })
