"""Normalize MCP tool results into an assertable structure."""

import contextlib
import json
from dataclasses import dataclass, field

from .client import ToolCallResult


@dataclass
class NormalizedResult:
    success: bool
    text: str
    json_value: object | None = None
    content_blocks: list[dict] = field(default_factory=list)
    error_text: str | None = None
    is_error: bool = False


def normalize(result: ToolCallResult) -> NormalizedResult:
    texts = [c.get("text", "") for c in result.content if c.get("text")]
    full_text = "\n".join(texts)

    json_value = None
    if full_text.strip():
        with contextlib.suppress(json.JSONDecodeError, TypeError):
            json_value = json.loads(full_text)
    if json_value is None:
        for block_text in texts:
            if block_text.strip():
                with contextlib.suppress(json.JSONDecodeError, TypeError):
                    json_value = json.loads(block_text)
                    break

    return NormalizedResult(
        success=result.success,
        text=full_text,
        json_value=json_value,
        content_blocks=result.content,
        error_text=result.error,
        is_error=not result.success,
    )
