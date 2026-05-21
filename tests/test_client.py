"""Integration tests for MCPTestClient against the echo fixture server."""

from mcptest.client import ErrorKind, MCPTestClient


async def test_list_tools_returns_all_four(echo_cmd):
    async with MCPTestClient(command=echo_cmd) as client:
        tools = await client.list_tools()
    names = {t["name"] for t in tools}
    assert names == {"echo", "add", "fail", "slow"}


async def test_list_tools_have_descriptions(echo_cmd):
    async with MCPTestClient(command=echo_cmd) as client:
        tools = await client.list_tools()
    for tool in tools:
        assert tool["description"], f"tool '{tool['name']}' missing description"


async def test_echo_success(echo_cmd):
    async with MCPTestClient(command=echo_cmd) as client:
        result = await client.call_tool("echo", {"text": "hello mcptest"})
    assert result.success is True
    assert result.error_kind == ErrorKind.NONE
    text = " ".join(c.get("text", "") for c in result.content)
    assert "hello mcptest" in text


async def test_echo_empty_string(echo_cmd):
    async with MCPTestClient(command=echo_cmd) as client:
        result = await client.call_tool("echo", {"text": ""})
    assert result.success is True


async def test_add_returns_json_with_result(echo_cmd):
    async with MCPTestClient(command=echo_cmd) as client:
        result = await client.call_tool("add", {"a": 10, "b": 5})
    assert result.success is True
    text = " ".join(c.get("text", "") for c in result.content)
    assert "15" in text


async def test_fail_returns_tool_error(echo_cmd):
    async with MCPTestClient(command=echo_cmd) as client:
        result = await client.call_tool("fail", {"message": "intentional failure"})
    assert result.success is False
    assert result.error_kind == ErrorKind.TOOL_ERROR
    assert result.error is not None


async def test_fail_preserves_message(echo_cmd):
    async with MCPTestClient(command=echo_cmd) as client:
        result = await client.call_tool("fail", {"message": "specific error message"})
    combined = (result.error or "") + " ".join(c.get("text", "") for c in result.content)
    assert "specific error message" in combined


async def test_duration_ms_is_set(echo_cmd):
    async with MCPTestClient(command=echo_cmd) as client:
        result = await client.call_tool("echo", {"text": "hi"})
    assert result.duration_ms > 0


async def test_unknown_tool_fails(echo_cmd):
    async with MCPTestClient(command=echo_cmd) as client:
        result = await client.call_tool("nonexistent_tool", {})
    assert result.success is False
