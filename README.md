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

By default, apismoke looks for a file named `apismoke.json` in the current directory.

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
## Installation

Requirements:

• Python 3.10 or newer
• pip installed for that Python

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

Run smoke checks using the default config file:
```bash
apismoke run
```
Override the base URL:
```bash
apismoke run --base-url https://staging.api.example.com
```
Add a bearer token:
```bash
apismoke run --bearer-token "$API_TOKEN"
```
Machine-readable output:
```bash
apismoke run --json
```
If the apismoke command is not on your PATH, you can run:
```bash
python3 -m apismoke.cli run
```

## Exit codes
•	0 — all checks passed
•	1 — one or more checks failed
•	2 — configuration or usage error

## Example output

[PASS] health (0.011s)
[PASS] version (0.001s)

PASS: 2/2 passed, 0 failed

## License

MIT