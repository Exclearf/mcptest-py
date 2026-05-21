"""Assertion library for MCP test results."""

import re

from .client import ToolCallResult
from .normalize import normalize


class TestAssertionError(Exception):
    def __init__(self, expected: str, actual: str, assertion_type: str):
        self.expected = expected
        self.actual = actual
        self.assertion_type = assertion_type
        super().__init__(f"[{assertion_type}] expected {expected}, got {actual}")


def evaluate_assertion(result: ToolCallResult, assertion: dict) -> None:
    norm = normalize(result)

    for key, expected in assertion.items():
        match key:
            case "status":
                actual = "success" if norm.success else "error"
                if actual != expected:
                    raise TestAssertionError(expected, actual, "status")

            case "result.type":
                if norm.json_value is None:
                    actual_type = "string" if norm.text else "empty"
                else:
                    type_map = {
                        list: "array", dict: "object", int: "number",
                        float: "number", bool: "boolean", type(None): "null",
                    }
                    actual_type = type_map.get(type(norm.json_value), "string")
                if actual_type != expected:
                    raise TestAssertionError(expected, actual_type, "result.type")

            case "result.length":
                if norm.json_value is not None and isinstance(norm.json_value, (list, dict)):
                    actual_len = len(norm.json_value)
                else:
                    actual_len = len(norm.text)
                _check_comparison(actual_len, expected, "result.length")

            case "contains":
                if str(expected) not in norm.text:
                    preview = norm.text[:100] + ("..." if len(norm.text) > 100 else "")
                    raise TestAssertionError(f"contains '{expected}'", f"'{preview}'", "contains")

            case "matches":
                if not re.search(str(expected), norm.text):
                    raise TestAssertionError(f"matches /{expected}/", norm.text[:100], "matches")

            case "schema":
                import jsonschema
                if norm.json_value is None:
                    raise TestAssertionError("valid JSON", norm.text[:100], "schema")
                try:
                    jsonschema.validate(norm.json_value, expected)
                except jsonschema.ValidationError as e:
                    raise TestAssertionError("matches schema", e.message, "schema") from e

            case "error.code":
                if norm.success:
                    raise TestAssertionError(
                        f"error code {expected}", "success (no error)", "error.code"
                    )
                if str(expected) not in (norm.error_text or ""):
                    raise TestAssertionError(
                        str(expected), norm.error_text or "no error text", "error.code"
                    )

            case _:
                raise TestAssertionError(key, "unknown assertion type", "unknown")


def _check_comparison(actual: int, expected: str | int, assertion_type: str):
    if isinstance(expected, int):
        if actual != expected:
            raise TestAssertionError(str(expected), str(actual), assertion_type)
        return

    expected = str(expected).strip()
    for op, fn in [
        (">=", lambda a, b: a >= b), ("<=", lambda a, b: a <= b),
        (">",  lambda a, b: a > b),  ("<",  lambda a, b: a < b),
        ("==", lambda a, b: a == b), ("!=", lambda a, b: a != b),
    ]:
        if expected.startswith(op):
            val = int(expected[len(op):].strip())
            if not fn(actual, val):
                raise TestAssertionError(f"{op} {val}", str(actual), assertion_type)
            return

    if actual != int(expected):
        raise TestAssertionError(expected, str(actual), assertion_type)
