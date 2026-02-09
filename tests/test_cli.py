"""Tests for CLI entry point and exit codes."""

import http.server
import json
import os
import tempfile
import threading

import pytest

from apismoke.cli import EXIT_CONFIG_ERROR, EXIT_FAIL, EXIT_OK, main


class MockHandler(http.server.BaseHTTPRequestHandler):
    routes: dict = {}

    def do_GET(self):
        if self.path in self.routes:
            status, headers, body = self.routes[self.path]
        else:
            status, headers, body = 404, {}, b"Not Found"
        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass


@pytest.fixture
def mock_server():
    handler = type("Handler", (MockHandler,), {"routes": {}})
    server = http.server.HTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{port}", handler
    server.shutdown()


@pytest.fixture
def tmpdir():
    with tempfile.TemporaryDirectory() as d:
        yield d


def _write_config(data, tmpdir, name="apismoke.json"):
    path = os.path.join(tmpdir, name)
    with open(path, "w") as f:
        json.dump(data, f)
    return path


class TestExitCodes:
    def test_no_subcommand(self):
        code = main([])
        assert code == EXIT_CONFIG_ERROR

    def test_missing_config_file(self):
        code = main(["run", "--config", "/nonexistent/apismoke.json"])
        assert code == EXIT_CONFIG_ERROR

    def test_invalid_config(self, tmpdir):
        path = os.path.join(tmpdir, "bad.json")
        with open(path, "w") as f:
            f.write("not json")
        code = main(["run", "--config", path])
        assert code == EXIT_CONFIG_ERROR

    def test_no_base_url(self, tmpdir):
        path = _write_config({"endpoints": [{"path": "/x"}]}, tmpdir)
        code = main(["run", "--config", path])
        assert code == EXIT_CONFIG_ERROR

    def test_all_pass(self, mock_server, tmpdir):
        base_url, handler = mock_server
        handler.routes["/health"] = (200, {}, b"ok")

        cfg = {"endpoints": [{"path": "/health", "name": "health"}]}
        path = _write_config(cfg, tmpdir)

        code = main(["run", "--config", path, "--base-url", base_url])
        assert code == EXIT_OK

    def test_some_fail(self, mock_server, tmpdir):
        base_url, handler = mock_server
        handler.routes["/health"] = (200, {}, b"ok")
        handler.routes["/fail"] = (500, {}, b"error")

        cfg = {
            "endpoints": [
                {"path": "/health", "name": "health"},
                {"path": "/fail", "name": "fail"},
            ]
        }
        path = _write_config(cfg, tmpdir)

        code = main(["run", "--config", path, "--base-url", base_url])
        assert code == EXIT_FAIL

    def test_json_output_flag(self, mock_server, tmpdir, capsys):
        base_url, handler = mock_server
        handler.routes["/health"] = (200, {}, b"ok")

        cfg = {"endpoints": [{"path": "/health", "name": "health"}]}
        path = _write_config(cfg, tmpdir)

        code = main(["run", "--config", path, "--base-url", base_url, "--json"])
        assert code == EXIT_OK

        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert data["passed"] is True
        assert data["total"] == 1

    def test_base_url_from_config(self, mock_server, tmpdir):
        base_url, handler = mock_server
        handler.routes["/ok"] = (200, {}, b"ok")

        cfg = {"base_url": base_url, "endpoints": [{"path": "/ok"}]}
        path = _write_config(cfg, tmpdir)

        code = main(["run", "--config", path])
        assert code == EXIT_OK

    def test_base_url_cli_overrides_config(self, mock_server, tmpdir):
        base_url, handler = mock_server
        handler.routes["/ok"] = (200, {}, b"ok")

        cfg = {
            "base_url": "http://wrong.example.com",
            "endpoints": [{"path": "/ok"}],
        }
        path = _write_config(cfg, tmpdir)

        code = main(["run", "--config", path, "--base-url", base_url])
        assert code == EXIT_OK


class TestJsonOutputDeterminism:
    def test_json_output_is_deterministic(self, mock_server, tmpdir, capsys):
        base_url, handler = mock_server
        handler.routes["/a"] = (200, {}, b"ok")
        handler.routes["/b"] = (200, {}, b"ok")

        cfg = {
            "endpoints": [
                {"path": "/a", "name": "alpha"},
                {"path": "/b", "name": "beta"},
            ]
        }
        path = _write_config(cfg, tmpdir)

        main(["run", "--config", path, "--base-url", base_url, "--json"])
        out1 = capsys.readouterr().out

        main(["run", "--config", path, "--base-url", base_url, "--json"])
        out2 = capsys.readouterr().out

        data1 = json.loads(out1)
        data2 = json.loads(out2)

        # Ignore timings — check structural determinism
        assert data1["passed"] == data2["passed"]
        assert data1["total"] == data2["total"]
        assert [r["name"] for r in data1["results"]] == [
            r["name"] for r in data2["results"]
        ]
        assert [r["name"] for r in data1["results"]] == ["alpha", "beta"]
