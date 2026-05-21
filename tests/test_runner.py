"""Integration tests for runner.py against the echo fixture server."""

import pytest

from mcptest.loader import load_suite
from mcptest.models import TestStatus
from mcptest.runner import run_suite


def make_suite(tmp_path, echo_cmd: str, tests_yaml: str) -> str:
    f = tmp_path / "mcptest.yml"
    f.write_text(f"server:\n  command: {echo_cmd}\ntests:\n{tests_yaml}")
    return f


async def test_passing_assertions(tmp_path, echo_cmd):
    f = make_suite(tmp_path, echo_cmd, """
  - name: echo works
    tool: echo
    input:
      text: hello
    assert:
      - status: success
      - contains: hello
  - name: fail returns error
    tool: fail
    input:
      message: oops
    assert:
      - status: error
""")
    result = await run_suite(load_suite(f))
    assert result.passed == 2
    assert result.failed == 0
    assert result.errors == 0


async def test_assertion_failure_recorded(tmp_path, echo_cmd):
    f = make_suite(tmp_path, echo_cmd, """
  - name: wrong assertion
    tool: echo
    input:
      text: hi
    assert:
      - status: error
""")
    result = await run_suite(load_suite(f))
    assert result.failed == 1
    assert result.results[0].failure_message is not None


async def test_skipped_test_counted(tmp_path, echo_cmd):
    f = make_suite(tmp_path, echo_cmd, """
  - name: skipped
    tool: echo
    input:
      text: hi
    skip: true
""")
    result = await run_suite(load_suite(f))
    assert result.skipped == 1
    assert result.total == 1
    assert result.results[0].status == TestStatus.SKIPPED


async def test_no_assertions_passes(tmp_path, echo_cmd):
    f = make_suite(tmp_path, echo_cmd, """
  - name: no assertions
    tool: echo
    input:
      text: hi
""")
    result = await run_suite(load_suite(f))
    assert result.passed == 1


async def test_mixed_pass_fail(tmp_path, echo_cmd):
    f = make_suite(tmp_path, echo_cmd, """
  - name: passes
    tool: echo
    input:
      text: hi
    assert:
      - status: success
  - name: fails
    tool: echo
    input:
      text: hi
    assert:
      - status: error
""")
    result = await run_suite(load_suite(f))
    assert result.passed == 1
    assert result.failed == 1
    assert result.total == 2


async def test_suite_duration_is_set(tmp_path, echo_cmd):
    f = make_suite(tmp_path, echo_cmd, """
  - name: t
    tool: echo
    input:
      text: hi
""")
    result = await run_suite(load_suite(f))
    assert result.duration_ms > 0


async def test_assertion_count_tracked(tmp_path, echo_cmd):
    f = make_suite(tmp_path, echo_cmd, """
  - name: two assertions
    tool: echo
    input:
      text: hello world
    assert:
      - status: success
      - contains: hello
""")
    result = await run_suite(load_suite(f))
    assert result.results[0].assertions_total == 2
    assert result.results[0].assertions_passed == 2
