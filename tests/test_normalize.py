"""Unit tests for normalize.py — no server required."""

from mcptest.client import ErrorKind, ToolCallResult
from mcptest.normalize import normalize


def _result(
    text_blocks: list[str],
    success: bool = True,
    error: str | None = None,
) -> ToolCallResult:
    return ToolCallResult(
        tool_name="test",
        success=success,
        content=[{"type": "text", "text": t} for t in text_blocks],
        error=error,
        error_kind=ErrorKind.NONE if success else ErrorKind.TOOL_ERROR,
    )


def test_plain_text_block():
    r = normalize(_result(["hello world"]))
    assert r.text == "hello world"
    assert r.json_value is None
    assert r.success is True
    assert r.is_error is False


def test_json_object_parsed():
    r = normalize(_result(['{"a": 1}']))
    assert r.json_value == {"a": 1}


def test_json_array_parsed():
    r = normalize(_result(['[1, 2, 3]']))
    assert r.json_value == [1, 2, 3]


def test_multi_block_concatenated_json():
    # Both blocks together form valid JSON
    r = normalize(_result(['{"a":', ' 1}']))
    assert r.json_value == {"a": 1}


def test_multi_block_fallback_to_per_block_json():
    # Joined text is not valid JSON, but the second block is
    r = normalize(_result(["summary text", '{"key": "value"}']))
    assert r.text == 'summary text\n{"key": "value"}'
    assert r.json_value == {"key": "value"}


def test_multi_block_all_plain_text():
    r = normalize(_result(["hello", "world"]))
    assert r.text == "hello\nworld"
    assert r.json_value is None


def test_empty_content():
    r = normalize(_result([]))
    assert r.text == ""
    assert r.json_value is None


def test_error_result_fields():
    r = normalize(_result(["something failed"], success=False, error="ValueError: oops"))
    assert r.success is False
    assert r.is_error is True
    assert r.error_text == "ValueError: oops"


def test_content_blocks_preserved():
    blocks = [{"type": "text", "text": "a"}, {"type": "text", "text": "b"}]
    result = ToolCallResult(tool_name="t", success=True, content=blocks)
    r = normalize(result)
    assert r.content_blocks == blocks
