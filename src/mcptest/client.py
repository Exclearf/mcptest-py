"""MCP test client — connects to servers via stdio or Streamable HTTP."""

import shlex
import time
from dataclasses import dataclass, field
from enum import StrEnum

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamablehttp_client


class ErrorKind(StrEnum):
    NONE = "none"
    TOOL_ERROR = "tool_error"
    TRANSPORT_ERROR = "transport_error"
    TIMEOUT = "timeout"
    SERVER_CRASH = "server_crash"


@dataclass
class ToolCallResult:
    tool_name: str
    success: bool
    content: list[dict] = field(default_factory=list)
    error: str | None = None
    error_kind: ErrorKind = ErrorKind.NONE
    duration_ms: float = 0


class MCPTestClient:
    def __init__(
        self,
        command: str | list[str] | None = None,
        url: str | None = None,
        env: dict[str, str] | None = None,
    ):
        self.command = command
        self.url = url
        self.env = env or {}
        self._session: ClientSession | None = None
        self._transport_cm = None
        self._session_cm = None

    async def __aenter__(self):
        if self.command:
            parts = shlex.split(self.command) if isinstance(self.command, str) else self.command
            server_params = StdioServerParameters(
                command=parts[0],
                args=parts[1:] if len(parts) > 1 else [],
                env=self.env or None,
            )
            self._transport_cm = stdio_client(server_params)
        elif self.url:
            self._transport_cm = streamablehttp_client(self.url)
        else:
            raise ValueError("Must provide either 'command' (stdio) or 'url' (HTTP)")

        streams = await self._transport_cm.__aenter__()
        # ClientSession must be used as a context manager — it starts the
        # internal message-reading loop in __aenter__; skipping it causes
        # initialize() to hang indefinitely waiting for a response.
        self._session_cm = ClientSession(*streams)
        self._session = await self._session_cm.__aenter__()
        await self._session.initialize()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._session_cm:
            await self._session_cm.__aexit__(exc_type, exc_val, exc_tb)
        if self._transport_cm:
            await self._transport_cm.__aexit__(exc_type, exc_val, exc_tb)
        self._session = None
        self._session_cm = None
        self._transport_cm = None

    async def list_tools(self) -> list[dict]:
        result = await self._session.list_tools()
        return [
            {"name": t.name, "description": t.description, "inputSchema": t.inputSchema}
            for t in result.tools
        ]

    async def call_tool(self, name: str, arguments: dict | None = None) -> ToolCallResult:
        start = time.monotonic()
        try:
            result = await self._session.call_tool(name, arguments or {})
            duration = (time.monotonic() - start) * 1000

            content = [{"type": c.type, "text": getattr(c, "text", None)} for c in result.content]

            if result.isError:
                return ToolCallResult(
                    tool_name=name,
                    success=False,
                    content=content,
                    error=_extract_error_text(result.content),
                    error_kind=ErrorKind.TOOL_ERROR,
                    duration_ms=duration,
                )

            return ToolCallResult(
                tool_name=name,
                success=True,
                content=content,
                duration_ms=duration,
            )
        except ConnectionError as e:
            return ToolCallResult(
                tool_name=name, success=False,
                error=str(e), error_kind=ErrorKind.TRANSPORT_ERROR,
                duration_ms=(time.monotonic() - start) * 1000,
            )
        except ProcessLookupError as e:
            return ToolCallResult(
                tool_name=name, success=False,
                error=str(e), error_kind=ErrorKind.SERVER_CRASH,
                duration_ms=(time.monotonic() - start) * 1000,
            )
        except Exception as e:
            return ToolCallResult(
                tool_name=name, success=False,
                error=str(e), error_kind=ErrorKind.TRANSPORT_ERROR,
                duration_ms=(time.monotonic() - start) * 1000,
            )


def _extract_error_text(content) -> str:
    texts = [getattr(c, "text", "") for c in content if getattr(c, "text", None)]
    return " ".join(texts) if texts else "Unknown tool error"
