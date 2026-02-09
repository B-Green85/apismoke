"""Tests for output formatting."""

import json

from apismoke.output import format_human, format_json


def _make_result(name, passed, duration=0.123, checks=None, **kwargs):
    r = {
        "name": name,
        "url": f"http://localhost/{name}",
        "expected_status": 200,
        "actual_status": 200 if passed else 500,
        "passed": passed,
        "duration_s": duration,
        "checks": checks or [
            {"check": "status_code", "passed": passed, "detail": "expected 200, got 200"}
        ],
    }
    r.update(kwargs)
    return r


class TestFormatHuman:
    def test_all_pass(self):
        results = [_make_result("health", True), _make_result("version", True)]
        output = format_human(results)
        assert "PASS" in output
        assert "health" in output
        assert "version" in output
        assert "2/2 passed" in output
        assert "0 failed" in output

    def test_some_fail(self):
        results = [_make_result("health", True), _make_result("down", False)]
        output = format_human(results)
        assert "FAIL" in output
        assert "1/2 passed" in output
        assert "1 failed" in output

    def test_error_shown(self):
        result = _make_result("broken", False, error="Connection refused")
        output = format_human([result])
        assert "Connection refused" in output

    def test_check_details_shown(self):
        result = _make_result(
            "keys",
            False,
            checks=[
                {"check": "status_code", "passed": True, "detail": "expected 200, got 200"},
                {"check": "json_key:ver", "passed": False, "detail": "key 'ver' missing"},
            ],
        )
        output = format_human([result])
        assert "+ status_code" in output
        assert "- json_key:ver" in output


class TestFormatJson:
    def test_structure(self):
        results = [_make_result("health", True)]
        output = format_json(results)
        data = json.loads(output)
        assert data["passed"] is True
        assert data["total"] == 1
        assert data["passed_count"] == 1
        assert data["failed_count"] == 0
        assert len(data["results"]) == 1

    def test_fail_structure(self):
        results = [_make_result("health", True), _make_result("down", False)]
        data = json.loads(format_json(results))
        assert data["passed"] is False
        assert data["total"] == 2
        assert data["passed_count"] == 1
        assert data["failed_count"] == 1

    def test_deterministic_ordering(self):
        results = [
            _make_result("a", True),
            _make_result("b", True),
            _make_result("c", True),
        ]
        output1 = format_json(results)
        output2 = format_json(results)
        assert output1 == output2

        data = json.loads(output1)
        names = [r["name"] for r in data["results"]]
        assert names == ["a", "b", "c"]

    def test_valid_json(self):
        results = [_make_result("x", True)]
        output = format_json(results)
        # Should not raise
        parsed = json.loads(output)
        assert isinstance(parsed, dict)
