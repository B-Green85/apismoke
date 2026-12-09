# apismoke

apismoke is a small CLI tool that runs deterministic **API smoke checks** and returns CI-friendly exit codes.

It answers one simple question:

Is this API reachable and behaving as expected right now?

apismoke is intentionally simple, offline-configured, and deterministic. It is designed for fast verification, not deep testing.

---

## Purpose

Before deployments, after deployments, or during incidents, teams often need a quick way to verify that an API is alive and returning expected responses.

apismoke provides a lightweight smoke check that:
- runs locally or in CI
- produces clear pass/fail results
- avoids external dependencies
- does not require OpenAPI or service discovery

It complements, but does not replace, full integration or load testing.

---

## What apismoke does

apismoke reads a local JSON configuration file describing endpoints to test.

For each endpoint, it:

- Sends an HTTP **GET** request
- Verifies the expected HTTP status code (default: 200)
- Optionally checks for the presence of specified top-level JSON keys
- Measures request duration
- Reports per-endpoint results in a deterministic order

Results are available in both human-readable and structured JSON formats.

---

## What apismoke does *not* do

apismoke deliberately does not:

- Perform load or performance testing
- Send POST/PUT/PATCH/DELETE requests
- Discover endpoints automatically
- Parse OpenAPI specifications
- Run checks in parallel
- Modify remote systems
- Use AI or heuristics

Its scope is limited to fast, explicit smoke verification.

---

## Configuration

By default, apismoke reads `apismoke.json` from the current directory. Use `--config` to point at a different file.

Example:

```json
{
  "base_url": "https://api.example.com",
  "endpoints": [
    {
      "name": "health",
      "path": "/health",
      "expected_status": 200
    },
    {
      "name": "version",
      "path": "/version",
      "expected_status": 200,
      "expect_json_keys": ["version"]
    }
  ]
}
```

### Top-level fields

| Field | Required | Description |
|---|---|---|
| `base_url` | No* | Base URL for all endpoints. A trailing `/` is stripped. *Required unless `--base-url` is passed. |
| `endpoints` | Yes | Non-empty list of endpoint objects, checked in the order given. |

### Endpoint fields

| Field | Required | Default | Description |
|---|---|---|---|
| `path` | Yes | — | Path appended to the base URL. A leading `/` is added if missing. |
| `name` | No | the `path` value | Label used in output. |
| `expected_status` | No | `200` | Integer HTTP status the response must return. Non-2xx values (e.g. `401`, `404`) are allowed. |
| `expect_json_keys` | No | — | List of top-level keys that must be present. The response body must be a JSON object, otherwise the check fails. |

The config is validated before any request is sent. A missing file, invalid JSON, a missing required field, or a field of the wrong type causes exit code `2`.

## Installation

Requirements:

- Python 3.10 or newer
- pip for that Python

apismoke uses only the Python standard library; it has no runtime dependencies.

Install from the project root:
```bash
python3 -m pip install -e .
```
Using a virtual environment:
```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .
```
User-level install (no admin rights):
```bash
python3 -m pip install --user -e .
```

## Usage

```
apismoke run [--config PATH] [--base-url URL] [--bearer-token TOKEN] [--timeout SECONDS] [--json]
```

| Option | Default | Description |
|---|---|---|
| `--config PATH` | `apismoke.json` | Path to the config file. |
| `--base-url URL` | — | Overrides `base_url` from the config. |
| `--bearer-token TOKEN` | — | Sends `Authorization: Bearer TOKEN` with every request. |
| `--timeout SECONDS` | `10` | Per-request timeout in seconds (decimals allowed). |
| `--json` | off | Print results as JSON instead of human-readable text. |

Examples:

Run smoke checks using the default config file:
```bash
apismoke run
```
Use a different config file:
```bash
apismoke run --config smoke/staging.json
```
Override the base URL:
```bash
apismoke run --base-url https://staging.api.example.com
```
Add a bearer token:
```bash
apismoke run --bearer-token "$API_TOKEN"
```
Set a shorter timeout:
```bash
apismoke run --timeout 2.5
```
Machine-readable output:
```bash
apismoke run --json
```
If the `apismoke` command is not on your PATH, you can run:
```bash
python3 -m apismoke.cli run
```

## How checks are evaluated

Endpoints are checked one at a time, in config order. Each endpoint produces one or more checks, and the endpoint passes only if all of its checks pass:

- `status_code`: the response status equals `expected_status`.
- `json_key:<key>`: one per entry in `expect_json_keys`; the key is present in the top-level JSON object.
- `json_parse`: added as a failure if `expect_json_keys` is set and the body is not valid JSON or not a JSON object.
- `connection`: added as a failure if the request could not complete (DNS failure, connection refused, timeout, etc.). No other checks run for that endpoint.

Redirects are followed automatically; the status of the final response is the one compared.

## Exit codes

- `0` — all checks passed
- `1` — one or more checks failed
- `2` — configuration or usage error (bad or missing config, no base URL, invalid arguments, or no subcommand given)

## Example output

Human-readable (default):

```
  [PASS] health (0.011s)
    + status_code: expected 200, got 200
  [FAIL] version (0.009s)
    + status_code: expected 200, got 200
    + json_key:version: key 'version' found
    - json_key:build: key 'build' missing

  FAIL: 1/2 passed, 1 failed
```

`+` marks a passing check, `-` a failing one. Connection failures are also shown on a `! error:` line.

JSON (`--json`), abbreviated:

```json
{
  "passed": false,
  "total": 2,
  "passed_count": 1,
  "failed_count": 1,
  "results": [
    {
      "name": "health",
      "url": "https://api.example.com/health",
      "expected_status": 200,
      "passed": true,
      "checks": [
        {
          "check": "status_code",
          "passed": true,
          "detail": "expected 200, got 200"
        }
      ],
      "duration_s": 0.0112,
      "actual_status": 200
    }
  ]
}
```

On a connection failure, `actual_status` is `null` and the result also has an `error` field with the error message.

## License

MIT
