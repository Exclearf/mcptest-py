"""Tests for multi-step flows using the stateful fixture server."""

import json

from mcptest.client import MCPTestClient


def _text(result) -> str:
    return " ".join(c.get("text", "") for c in result.content)


async def test_create_and_get(stateful_cmd):
    async with MCPTestClient(command=stateful_cmd) as client:
        result = await client.call_tool("create_item", {"key": "foo", "value": "bar"})
        assert result.success
        assert json.loads(_text(result)) == {"created": "foo"}

        result = await client.call_tool("get_item", {"key": "foo"})
        assert result.success
        assert json.loads(_text(result)) == {"key": "foo", "value": "bar"}


async def test_delete_removes_item(stateful_cmd):
    async with MCPTestClient(command=stateful_cmd) as client:
        await client.call_tool("create_item", {"key": "x", "value": "1"})

        result = await client.call_tool("delete_item", {"key": "x"})
        assert result.success
        assert json.loads(_text(result)) == {"deleted": "x"}

        result = await client.call_tool("get_item", {"key": "x"})
        assert not result.success


async def test_list_items(stateful_cmd):
    async with MCPTestClient(command=stateful_cmd) as client:
        await client.call_tool("create_item", {"key": "a", "value": "1"})
        await client.call_tool("create_item", {"key": "b", "value": "2"})

        result = await client.call_tool("list_items", {})
        assert result.success
        keys = json.loads(_text(result))
        assert set(keys) == {"a", "b"}


async def test_get_missing_key_fails(stateful_cmd):
    async with MCPTestClient(command=stateful_cmd) as client:
        result = await client.call_tool("get_item", {"key": "does_not_exist"})
        assert not result.success


async def test_delete_missing_key_fails(stateful_cmd):
    async with MCPTestClient(command=stateful_cmd) as client:
        result = await client.call_tool("delete_item", {"key": "ghost"})
        assert not result.success


async def test_overwrite_item(stateful_cmd):
    async with MCPTestClient(command=stateful_cmd) as client:
        await client.call_tool("create_item", {"key": "k", "value": "old"})
        await client.call_tool("create_item", {"key": "k", "value": "new"})

        result = await client.call_tool("get_item", {"key": "k"})
        assert result.success
        assert json.loads(_text(result))["value"] == "new"
