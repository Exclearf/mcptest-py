"""Minimal MCP server for testing mcptest itself.

Tools:
  echo(text)     — returns the text back (happy path)
  add(a, b)      — returns {"result": a+b} as JSON (tests result.type: object)
  fail(message)  — raises an error (tests the error path)
  slow(seconds)  — sleeps then echoes (tests timeout handling)

Run standalone:
  python tests/fixtures/echo_server.py
"""

import asyncio
import json

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("echo-server")


@mcp.tool()
def echo(text: str) -> str:
    """Echo the input text back unchanged."""
    return text


@mcp.tool()
def add(a: float, b: float) -> str:
    """Add two numbers and return the result as JSON."""
    return json.dumps({"result": a + b})


@mcp.tool()
def fail(message: str) -> str:
    """Always fails — for testing error assertions."""
    raise ValueError(message)


@mcp.tool()
async def slow(seconds: float = 2.0) -> str:
    """Sleep for the given number of seconds, then echo — for testing timeouts."""
    await asyncio.sleep(seconds)
    return f"Slept for {seconds}s"


if __name__ == "__main__":
    mcp.run()
