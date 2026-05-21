"""Unit tests for loader.py — file parsing and validation."""

import pytest

from mcptest.loader import load_suite


def write_yaml(tmp_path, content: str):
    f = tmp_path / "mcptest.yml"
    f.write_text(content)
    return f


def test_load_basic_suite(tmp_path):
    f = write_yaml(tmp_path, """
server:
  command: python server.py
tests:
  - name: "test one"
    tool: echo
    input:
      text: hi
    assert:
      - status: success
""")
    suite = load_suite(f)
    assert suite.name == "mcptest"
    assert len(suite.tests) == 1
    assert suite.tests[0].name == "test one"
    assert suite.tests[0].tool == "echo"
    assert suite.tests[0].input == {"text": "hi"}
    assert suite.server.command == "python server.py"


def test_file_not_found():
    from pathlib import Path
    with pytest.raises(FileNotFoundError):
        load_suite(Path("/nonexistent/mcptest.yml"))


def test_no_command_or_url_raises(tmp_path):
    f = write_yaml(tmp_path, """
server: {}
tests: []
""")
    with pytest.raises(ValueError, match="command"):
        load_suite(f)


def test_url_server_config(tmp_path):
    f = write_yaml(tmp_path, """
server:
  url: http://localhost:8080/mcp
tests: []
""")
    suite = load_suite(f)
    assert suite.server.url == "http://localhost:8080/mcp"
    assert suite.server.command is None


def test_skip_defaults_false(tmp_path):
    f = write_yaml(tmp_path, """
server:
  command: python server.py
tests:
  - name: t
    tool: echo
""")
    suite = load_suite(f)
    assert suite.tests[0].skip is False


def test_skip_explicit_true(tmp_path):
    f = write_yaml(tmp_path, """
server:
  command: python server.py
tests:
  - name: t
    tool: echo
    skip: true
""")
    suite = load_suite(f)
    assert suite.tests[0].skip is True


def test_timeout_default(tmp_path):
    f = write_yaml(tmp_path, """
server:
  command: python server.py
tests:
  - name: t
    tool: echo
""")
    suite = load_suite(f)
    assert suite.tests[0].timeout == 30.0


def test_timeout_explicit(tmp_path):
    f = write_yaml(tmp_path, """
server:
  command: python server.py
tests:
  - name: t
    tool: echo
    timeout: 5.0
""")
    suite = load_suite(f)
    assert suite.tests[0].timeout == 5.0


def test_empty_tests_list(tmp_path):
    f = write_yaml(tmp_path, """
server:
  command: python server.py
tests: []
""")
    suite = load_suite(f)
    assert suite.tests == []
