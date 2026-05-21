"""mcptest — automated testing for MCP servers."""

__version__ = "0.1.0"

from .client import ErrorKind, MCPTestClient, ToolCallResult

__all__ = ["ErrorKind", "MCPTestClient", "ToolCallResult", "__version__"]
