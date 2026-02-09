"""Tests for config parsing and validation."""

import json
import os
import tempfile

import pytest

from apismoke.config import ConfigError, load_config, resolve_base_url


def _write_config(data, tmpdir):
    path = os.path.join(tmpdir, "apismoke.json")
    with open(path, "w") as f:
        json.dump(data, f)
    return path


@pytest.fixture
def tmpdir():
    with tempfile.TemporaryDirectory() as d:
        yield d


# --- load_config ---


class TestLoadConfig:
    def test_valid_minimal(self, tmpdir):
        cfg = {"base_url": "http://localhost", "endpoints": [{"path": "/health"}]}
        path = _write_config(cfg, tmpdir)
        result = load_config(path)
        assert result["base_url"] == "http://localhost"
        assert len(result["endpoints"]) == 1

    def test_valid_full_endpoint(self, tmpdir):
        cfg = {
            "base_url": "http://localhost",
            "endpoints": [
                {
                    "name": "version",
                    "path": "/version",
                    "expected_status": 200,
                    "expect_json_keys": ["version", "build"],
                }
            ],
        }
        path = _write_config(cfg, tmpdir)
        result = load_config(path)
        assert result["endpoints"][0]["name"] == "version"
        assert result["endpoints"][0]["expect_json_keys"] == ["version", "build"]

    def test_missing_file(self):
        with pytest.raises(ConfigError, match="not found"):
            load_config("/nonexistent/apismoke.json")

    def test_invalid_json(self, tmpdir):
        path = os.path.join(tmpdir, "bad.json")
        with open(path, "w") as f:
            f.write("{not json")
        with pytest.raises(ConfigError, match="Invalid JSON"):
            load_config(path)

    def test_not_an_object(self, tmpdir):
        path = os.path.join(tmpdir, "list.json")
        with open(path, "w") as f:
            json.dump([1, 2, 3], f)
        with pytest.raises(ConfigError, match="must be a JSON object"):
            load_config(path)

    def test_missing_endpoints_key(self, tmpdir):
        path = _write_config({"base_url": "http://x"}, tmpdir)
        with pytest.raises(ConfigError, match="'endpoints'"):
            load_config(path)

    def test_endpoints_not_a_list(self, tmpdir):
        path = _write_config({"endpoints": "nope"}, tmpdir)
        with pytest.raises(ConfigError, match="must be a list"):
            load_config(path)

    def test_empty_endpoints(self, tmpdir):
        path = _write_config({"endpoints": []}, tmpdir)
        with pytest.raises(ConfigError, match="must not be empty"):
            load_config(path)

    def test_endpoint_not_object(self, tmpdir):
        path = _write_config({"endpoints": ["nope"]}, tmpdir)
        with pytest.raises(ConfigError, match="must be an object"):
            load_config(path)

    def test_endpoint_missing_path(self, tmpdir):
        path = _write_config({"endpoints": [{"name": "x"}]}, tmpdir)
        with pytest.raises(ConfigError, match="'path'"):
            load_config(path)

    def test_endpoint_path_not_string(self, tmpdir):
        path = _write_config({"endpoints": [{"path": 123}]}, tmpdir)
        with pytest.raises(ConfigError, match="'path' must be a string"):
            load_config(path)

    def test_endpoint_status_not_int(self, tmpdir):
        path = _write_config(
            {"endpoints": [{"path": "/x", "expected_status": "200"}]}, tmpdir
        )
        with pytest.raises(ConfigError, match="'expected_status' must be an integer"):
            load_config(path)

    def test_endpoint_status_bool_rejected(self, tmpdir):
        path = _write_config(
            {"endpoints": [{"path": "/x", "expected_status": True}]}, tmpdir
        )
        with pytest.raises(ConfigError, match="'expected_status' must be an integer"):
            load_config(path)

    def test_expect_json_keys_not_list(self, tmpdir):
        path = _write_config(
            {"endpoints": [{"path": "/x", "expect_json_keys": "key"}]}, tmpdir
        )
        with pytest.raises(ConfigError, match="must be a list"):
            load_config(path)

    def test_expect_json_keys_item_not_string(self, tmpdir):
        path = _write_config(
            {"endpoints": [{"path": "/x", "expect_json_keys": [1]}]}, tmpdir
        )
        with pytest.raises(ConfigError, match="must be a string"):
            load_config(path)

    def test_base_url_not_string(self, tmpdir):
        path = _write_config(
            {"base_url": 123, "endpoints": [{"path": "/x"}]}, tmpdir
        )
        with pytest.raises(ConfigError, match="'base_url' must be a string"):
            load_config(path)


# --- resolve_base_url ---


class TestResolveBaseUrl:
    def test_cli_override_wins(self):
        config = {"base_url": "http://config.example.com"}
        assert resolve_base_url(config, "http://cli.example.com") == "http://cli.example.com"

    def test_falls_back_to_config(self):
        config = {"base_url": "http://config.example.com"}
        assert resolve_base_url(config, None) == "http://config.example.com"

    def test_strips_trailing_slash(self):
        config = {"base_url": "http://example.com/"}
        assert resolve_base_url(config, None) == "http://example.com"

    def test_strips_trailing_slash_cli(self):
        assert resolve_base_url({}, "http://x.com/api/") == "http://x.com/api"

    def test_no_base_url_raises(self):
        with pytest.raises(ConfigError, match="No base URL"):
            resolve_base_url({}, None)
