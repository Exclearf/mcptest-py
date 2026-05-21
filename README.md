# mcptest

> Automated testing for MCP servers. Like pytest, but for your tools.

[![PyPI](https://img.shields.io/pypi/v/mcptest-py)](https://pypi.org/project/mcptest-py/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![CI](https://github.com/YOUR/mcptest/actions/workflows/ci.yml/badge.svg)]()

**mcptest** is a CLI tool for writing and running automated tests against [MCP](https://modelcontextprotocol.io) servers. You describe tests in a YAML file, point it at your server, and get back pass/fail results with assertion details.

---

## Install

```bash
pip install mcptest-py
```

Requires Python 3.11+.

---

## Quick start

**1. Generate a test file from your server:**

```bash
mcptest init -c "python my_server.py"
```

This connects to your server, lists its tools, and writes `mcptest.yml` with a skeleton test for each one.

**2. Edit the generated file:**

```yaml
server:
  command: python my_server.py

tests:
  - name: "search returns results"
    tool: search_files
    input:
      query: "hello"
    assert:
      - status: success
      - result.length: "> 0"
```

**3. Run:**

```bash
mcptest run
```

```
  mcptest — default
 ─────────────────────────────────────────────────────
  ✓  search returns results   search_files   45ms   2/2
 ─────────────────────────────────────────────────────

  1 passed · 45ms
```

---

## Test file format

### Server block

```yaml
server:
  command: python my_server.py        # stdio transport
  # url: http://localhost:8000/mcp   # or Streamable HTTP
  env:
    API_KEY: secret
    DEBUG: "1"
```

Either `command` or `url` is required. `env` is optional — variables are merged into the server process environment.

### Test case

```yaml
tests:
  - name: "descriptive test name"   # required, shown in output
    tool: tool_name                 # required, must match a tool the server exposes
    input:                          # arguments passed to the tool (default: {})
      key: value
    assert:                         # list of assertions (default: [])
      - status: success
    skip: false                     # set true to skip without deleting (default: false)
    timeout: 30.0                   # seconds before the call is aborted (default: 30)
```

---

## Assertions

Each assertion in the `assert` list is a single-key dict. All assertions in a test must pass for the test to pass; evaluation stops at the first failure.

### `status`

Checks whether the tool call succeeded or errored.

```yaml
assert:
  - status: success   # tool returned without error
  - status: error     # tool raised an exception or returned isError=true
```

### `contains`

Checks that the tool's text output contains a substring.

```yaml
assert:
  - contains: "hello"
  - contains: "42"
```

### `matches`

Checks that the text output matches a regular expression.

```yaml
assert:
  - matches: "^\\d{4}-\\d{2}-\\d{2}$"   # ISO date
  - matches: "error|warning"
```

### `result.type`

Checks the JSON type of the output (the tool must return valid JSON).

```yaml
assert:
  - result.type: object    # JSON object {}
  - result.type: array     # JSON array []
  - result.type: string
  - result.type: number
  - result.type: boolean
  - result.type: null
```

### `result.length`

Checks the length of the JSON array/object, or the length of the text output.

```yaml
assert:
  - result.length: 3        # exactly 3
  - result.length: "> 0"    # at least one item
  - result.length: "<= 100"
  - result.length: "!= 0"
```

Operators: `>`, `<`, `>=`, `<=`, `==`, `!=`.

### `schema`

Validates the JSON output against a JSON Schema.

```yaml
assert:
  - schema:
      type: object
      required: [id, name]
      properties:
        id:
          type: integer
        name:
          type: string
```

### `error.code`

When `status: error`, checks that the error message contains a specific string.

```yaml
assert:
  - status: error
  - error.code: "NOT_FOUND"
```

---

## Commands

### `mcptest run`

Run the YAML test suite.

```bash
mcptest run                          # looks for mcptest.yml / mcptest.yaml
mcptest run -f path/to/tests.yml
mcptest run --json                   # machine-readable JSON output
mcptest run --junit report.xml       # JUnit XML for CI integration
mcptest run --no-fail                # always exit 0 (don't fail CI on test failures)
```

Exit code is `1` if any tests fail or error, `0` otherwise (unless `--no-fail`).

---

### `mcptest init`

Connect to a server and generate a `mcptest.yml` skeleton.

```bash
mcptest init -c "python my_server.py"         # stdio
mcptest init -u http://localhost:8000/mcp     # HTTP
mcptest init -c "python server.py" -o custom.yml --force
```

For each tool, two test cases are generated:

- A **success case** pre-filled with minimal valid arguments inferred from the tool's JSON Schema.
- An **error case** marked `skip: true` as a placeholder for you to fill in.

---

### `mcptest audit`

Auto-discover all tools and lint their schemas without writing any test cases.

```bash
mcptest audit -c "python my_server.py"
mcptest audit -u http://localhost:8000/mcp
mcptest audit -f mcptest.yml                  # read server config from YAML
mcptest audit --mode smoke                    # also call each tool (may have side effects)
mcptest audit --json
```

Schema checks:

| Severity | Check |
|----------|-------|
| `warn` | Tool has no `description` |
| `error` | `inputSchema.type` is not `"object"` |
| `info` | A parameter has no `description` |
| `warn` | A parameter has no `type` |

Smoke mode (`--mode smoke`) calls each tool with minimal synthesized arguments and reports whether it succeeded or errored.

---

### `mcptest check`

Run a health check on the server and produce an A–F grade.

```bash
mcptest check -c "python my_server.py"
mcptest check -f mcptest.yml --strict         # treat warnings as failures
mcptest check --json
```

Checks performed:

| Check | What it verifies |
|-------|-----------------|
| `initialization` | Server starts and responds to `initialize` |
| `list_tools` | Server responds to `tools/list` |
| `tool_description` | Every tool has a `description` (warn, or fail with `--strict`) |
| `input_schema_type` | Every tool's `inputSchema.type` is `"object"` |
| `unique_names` | No duplicate tool names |

**Grading:**

| Grade | Condition |
|-------|-----------|
| A | Zero failures, zero warnings |
| B | Zero failures, some warnings |
| C | Failures in < 20% of checks |
| D | Failures in 20–49% of checks |
| F | Failures in ≥ 50% of checks |

---

## Environment variables

Pass environment variables to the server process with `--env`:

```bash
mcptest audit -c "python server.py" --env API_KEY=abc --env DEBUG=1
mcptest check -c "python server.py" --env DB_URL=postgres://localhost/test
```

Or set them in the YAML `server.env` block (see [Server block](#server-block)).

---

## Transports

| Transport | How to use |
|-----------|-----------|
| **stdio** | `-c "command args"` — mcptest spawns the server as a subprocess and communicates over stdin/stdout |
| **Streamable HTTP** | `-u http://host/mcp` — mcptest connects to an already-running HTTP server |

---

## CI integration

### JUnit XML

```bash
mcptest run --junit results.xml
```

Compatible with GitHub Actions, Jenkins, GitLab CI, and any other CI system that reads JUnit reports.

### GitHub Actions example

```yaml
- name: Run MCP tests
  run: mcptest run --junit results.xml --no-fail

- name: Publish test results
  uses: mikepenz/action-junit-report@v4
  with:
    report_paths: results.xml
```

### Exit codes

| Code | Meaning |
|------|---------|
| `0` | All tests passed (or `--no-fail` is set) |
| `1` | One or more tests failed or errored |

---

## Python API

The client is usable directly from Python if you need to drive an MCP server programmatically.

```python
import asyncio
from mcptest import MCPTestClient

async def main():
    async with MCPTestClient(command="python my_server.py") as client:
        tools = await client.list_tools()
        result = await client.call_tool("search_files", {"query": "hello"})

        print(result.success)       # True / False
        print(result.content)       # list of {"type": "text", "text": "..."} blocks
        print(result.error)         # error string or None
        print(result.error_kind)    # ErrorKind enum: NONE / TOOL_ERROR / TRANSPORT_ERROR / ...
        print(result.duration_ms)   # float

asyncio.run(main())
```

HTTP transport:

```python
async with MCPTestClient(url="http://localhost:8000/mcp") as client:
    ...
```

---

## Architecture

```
mcptest/
├── cli.py          # Click commands: run, audit, check, init
├── runner.py       # Executes test suites; fresh connection per test
├── assertions.py   # Assertion DSL evaluation
├── normalize.py    # Converts raw tool output to assertable structure
├── audit.py        # Schema linting and smoke testing
├── checker.py      # Health check and A-F grading
├── loader.py       # YAML parsing → TestSuite model
├── models.py       # Pydantic data models
├── reporter.py     # Rich terminal output, JSON, JUnit XML
└── client.py       # MCP protocol client (stdio + HTTP transports)
```

**Request flow for `mcptest run`:**

```
cli.py (run)
  └── loader.py       parse YAML → TestSuite
  └── runner.py       for each test:
        └── client.py   connect to server, call_tool()
        └── normalize.py  extract text + JSON from response
        └── assertions.py evaluate each assertion
  └── reporter.py     print table / JSON / write JUnit XML
```

Each test gets its own fresh server connection. This means a crashed or stateful server cannot contaminate subsequent tests.

---

## License

MIT
