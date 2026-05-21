"""Stateful MCP fixture server — in-memory key/value store."""

import json

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("stateful-server")

store: dict[str, str] = {}


@mcp.tool()
def create_item(key: str, value: str) -> str:
    """Create or overwrite an item in the store."""
    store[key] = value
    return json.dumps({"created": key})


@mcp.tool()
def get_item(key: str) -> str:
    """Retrieve an item from the store by key."""
    if key not in store:
        raise KeyError(f"Key '{key}' not found")
    return json.dumps({"key": key, "value": store[key]})


@mcp.tool()
def delete_item(key: str) -> str:
    """Delete an item from the store."""
    if key not in store:
        raise KeyError(f"Key '{key}' not found")
    del store[key]
    return json.dumps({"deleted": key})


@mcp.tool()
def list_items() -> str:
    """List all keys in the store."""
    return json.dumps(list(store.keys()))


if __name__ == "__main__":
    mcp.run(transport="stdio")
