"""Unit tests for assertions.py — covers every assertion type."""

import pytest

from mcptest.assertions import TestAssertionError, evaluate_assertion
from mcptest.client import ErrorKind, ToolCallResult


def ok(text: str) -> ToolCallResult:
    return ToolCallResult(
        tool_name="test", success=True,
        content=[{"type": "text", "text": text}],
    )


def err(text: str) -> ToolCallResult:
    return ToolCallResult(
        tool_name="test", success=False,
        content=[{"type": "text", "text": text}],
        error=text, error_kind=ErrorKind.TOOL_ERROR,
    )


# --- status ---

def test_status_success_passes():
    evaluate_assertion(ok("hi"), {"status": "success"})


def test_status_error_passes():
    evaluate_assertion(err("oops"), {"status": "error"})


def test_status_success_fails_on_error_result():
    with pytest.raises(TestAssertionError) as exc:
        evaluate_assertion(err("oops"), {"status": "success"})
    assert exc.value.assertion_type == "status"


def test_status_error_fails_on_success_result():
    with pytest.raises(TestAssertionError):
        evaluate_assertion(ok("hi"), {"status": "error"})


# --- result.type ---

def test_result_type_string():
    evaluate_assertion(ok("hello"), {"result.type": "string"})


def test_result_type_object():
    evaluate_assertion(ok('{"a": 1}'), {"result.type": "object"})


def test_result_type_array():
    evaluate_assertion(ok('[1, 2, 3]'), {"result.type": "array"})


def test_result_type_number_int():
    evaluate_assertion(ok('42'), {"result.type": "number"})


def test_result_type_number_float():
    evaluate_assertion(ok('3.14'), {"result.type": "number"})


def test_result_type_wrong():
    with pytest.raises(TestAssertionError) as exc:
        evaluate_assertion(ok("hello"), {"result.type": "object"})
    assert exc.value.assertion_type == "result.type"


# --- result.length ---

def test_result_length_array_exact():
    evaluate_assertion(ok('[1, 2, 3]'), {"result.length": 3})


def test_result_length_gt():
    evaluate_assertion(ok('[1, 2, 3]'), {"result.length": "> 0"})


def test_result_length_gte():
    evaluate_assertion(ok('[1, 2, 3]'), {"result.length": ">= 3"})


def test_result_length_lt():
    evaluate_assertion(ok('[1]'), {"result.length": "< 5"})


def test_result_length_string_fallback():
    evaluate_assertion(ok("hello"), {"result.length": 5})


def test_result_length_fails():
    with pytest.raises(TestAssertionError):
        evaluate_assertion(ok('[1]'), {"result.length": "> 5"})


# --- contains ---

def test_contains_passes():
    evaluate_assertion(ok("hello world"), {"contains": "hello"})


def test_contains_fails():
    with pytest.raises(TestAssertionError) as exc:
        evaluate_assertion(ok("hello world"), {"contains": "nope"})
    assert exc.value.assertion_type == "contains"


# --- matches ---

def test_matches_passes():
    evaluate_assertion(ok("abc123"), {"matches": r"\d+"})


def test_matches_fails():
    with pytest.raises(TestAssertionError) as exc:
        evaluate_assertion(ok("abc"), {"matches": r"\d+"})
    assert exc.value.assertion_type == "matches"


# --- schema ---

def test_schema_object_passes():
    evaluate_assertion(
        ok('{"name": "alice", "age": 30}'),
        {"schema": {"type": "object", "required": ["name"]}},
    )


def test_schema_fails_missing_required_field():
    with pytest.raises(TestAssertionError) as exc:
        evaluate_assertion(
            ok('{"age": 30}'),
            {"schema": {"type": "object", "required": ["name"]}},
        )
    assert exc.value.assertion_type == "schema"


def test_schema_fails_not_json():
    with pytest.raises(TestAssertionError):
        evaluate_assertion(ok("not json"), {"schema": {"type": "object"}})


# --- error.code ---

def test_error_code_passes():
    evaluate_assertion(err("-32602 invalid params"), {"error.code": -32602})


def test_error_code_fails_on_success():
    with pytest.raises(TestAssertionError) as exc:
        evaluate_assertion(ok("fine"), {"error.code": -32602})
    assert "success" in exc.value.actual


def test_error_code_fails_wrong_code():
    with pytest.raises(TestAssertionError):
        evaluate_assertion(err("error -32600"), {"error.code": -32602})


# --- unknown key ---

def test_unknown_assertion_type_raises():
    with pytest.raises(TestAssertionError) as exc:
        evaluate_assertion(ok("hi"), {"bogus_key": "value"})
    assert exc.value.assertion_type == "unknown"
