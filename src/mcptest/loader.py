"""Load and validate YAML test suites."""

from pathlib import Path

import yaml

from .models import ServerConfig, TestCase, TestSuite

DEFAULT_FILES = ["mcptest.yml", "mcptest.yaml", ".mcptest.yml"]


def find_test_file(path: Path | None = None) -> Path:
    if path:
        if not path.exists():
            raise FileNotFoundError(f"Test file not found: {path}")
        return path
    for name in DEFAULT_FILES:
        candidate = Path.cwd() / name
        if candidate.exists():
            return candidate
    raise FileNotFoundError(f"No test file found. Create one of: {', '.join(DEFAULT_FILES)}")


def load_suite(path: Path | None = None) -> TestSuite:
    file = find_test_file(path)
    with open(file) as f:
        data = yaml.safe_load(f)

    server = ServerConfig(**data.get("server", {}))
    server.validate_connection()
    tests = [
        TestCase(
            name=t["name"],
            tool=t["tool"],
            input=t.get("input", {}),
            assert_=t.get("assert", []),
            skip=t.get("skip", False),
            timeout=t.get("timeout", 30.0),
        )
        for t in data.get("tests", [])
    ]
    return TestSuite(server=server, tests=tests, name=file.stem)
