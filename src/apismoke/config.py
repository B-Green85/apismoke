"""Config file parsing and validation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ConfigError(Exception):
    """Raised when the config file is invalid or missing."""


def load_config(path: str) -> dict[str, Any]:
    """Load and validate a JSON config file.

    Returns the parsed config dict with base_url and endpoints.
    Raises ConfigError on any problem.
    """
    filepath = Path(path)
    if not filepath.exists():
        raise ConfigError(f"Config file not found: {path}")

    try:
        text = filepath.read_text(encoding="utf-8")
    except OSError as e:
        raise ConfigError(f"Cannot read config file: {e}") from e

    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise ConfigError(f"Invalid JSON in config file: {e}") from e

    if not isinstance(data, dict):
        raise ConfigError("Config must be a JSON object")

    _validate_config(data)
    return data


def _validate_config(data: dict[str, Any]) -> None:
    """Validate config structure and types."""
    if "endpoints" not in data:
        raise ConfigError("Config missing required key: 'endpoints'")

    endpoints = data["endpoints"]
    if not isinstance(endpoints, list):
        raise ConfigError("'endpoints' must be a list")

    if len(endpoints) == 0:
        raise ConfigError("'endpoints' must not be empty")

    if "base_url" in data and not isinstance(data["base_url"], str):
        raise ConfigError("'base_url' must be a string")

    for i, ep in enumerate(endpoints):
        _validate_endpoint(ep, i)


def _validate_endpoint(ep: Any, index: int) -> None:
    """Validate a single endpoint entry."""
    prefix = f"endpoints[{index}]"

    if not isinstance(ep, dict):
        raise ConfigError(f"{prefix}: must be an object")

    if "path" not in ep:
        raise ConfigError(f"{prefix}: missing required key 'path'")

    if not isinstance(ep["path"], str):
        raise ConfigError(f"{prefix}: 'path' must be a string")

    if "name" in ep and not isinstance(ep["name"], str):
        raise ConfigError(f"{prefix}: 'name' must be a string")

    if "expected_status" in ep:
        status = ep["expected_status"]
        if not isinstance(status, int) or isinstance(status, bool):
            raise ConfigError(f"{prefix}: 'expected_status' must be an integer")

    if "expect_json_keys" in ep:
        keys = ep["expect_json_keys"]
        if not isinstance(keys, list):
            raise ConfigError(f"{prefix}: 'expect_json_keys' must be a list")
        for j, key in enumerate(keys):
            if not isinstance(key, str):
                raise ConfigError(
                    f"{prefix}: 'expect_json_keys[{j}]' must be a string"
                )


def resolve_base_url(
    config: dict[str, Any], cli_override: str | None
) -> str:
    """Determine the base URL from CLI flag or config.

    CLI --base-url takes precedence over config base_url.
    Raises ConfigError if no base URL is available.
    """
    url = cli_override or config.get("base_url")
    if not url:
        raise ConfigError(
            "No base URL provided. Use --base-url or set 'base_url' in config."
        )
    # Strip trailing slash for consistent joining
    return url.rstrip("/")
