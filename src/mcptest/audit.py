"""Auto-discovery and schema quality checking of MCP server tools."""

import asyncio
from dataclasses import dataclass, field

from .client import ErrorKind, MCPTestClient, ToolCallResult


@dataclass
class AuditResult:
    server: str
    tools_found: int
    mode: str
    schema_issues: list[dict] = field(default_factory=list)
    smoke_results: list[ToolCallResult] = field(default_factory=list)
    tools_succeeded: int = 0
    tools_errored: int = 0


async def audit_server(
    command: str | None = None,
    url: str | None = None,
    timeout: float = 10.0,
    mode: str = "schema",
    env: dict[str, str] | None = None,
) -> AuditResult:
    schema_issues: list[dict] = []
    smoke_results: list[ToolCallResult] = []

    async with MCPTestClient(command=command, url=url, env=env) as client:
        tools = await client.list_tools()

        for tool in tools:
            schema_issues.extend(_check_schema(tool))

            if mode == "smoke":
                minimal_args = _generate_minimal_args(tool.get("inputSchema", {}))
                try:
                    result = await asyncio.wait_for(
                        client.call_tool(tool["name"], minimal_args), timeout=timeout,
                    )
                except TimeoutError:
                    result = ToolCallResult(
                        tool_name=tool["name"],
                        success=False,
                        error=f"Timed out after {timeout}s",
                        error_kind=ErrorKind.TIMEOUT,
                    )
                smoke_results.append(result)

    return AuditResult(
        server=command or url or "unknown",
        tools_found=len(tools),
        mode=mode,
        schema_issues=schema_issues,
        smoke_results=smoke_results,
        tools_succeeded=sum(1 for r in smoke_results if r.success),
        tools_errored=sum(1 for r in smoke_results if not r.success),
    )


def _check_schema(tool: dict) -> list[dict]:
    issues = []
    name = tool["name"]
    if not tool.get("description"):
        issues.append({"tool": name, "severity": "warn", "issue": "Missing description"})
    schema = tool.get("inputSchema", {})
    if schema and schema.get("type") != "object":
        issues.append({"tool": name, "severity": "error",
                       "issue": "inputSchema.type must be 'object'"})
    for prop_name, prop_def in schema.get("properties", {}).items():
        if not prop_def.get("description"):
            issues.append({"tool": name, "severity": "info",
                           "issue": f"Parameter '{prop_name}' has no description"})
        if not prop_def.get("type"):
            issues.append({"tool": name, "severity": "warn",
                           "issue": f"Parameter '{prop_name}' has no type"})
    return issues


def _generate_minimal_args(schema: dict) -> dict:
    args = {}
    properties = schema.get("properties", {})
    for name in schema.get("required", []):
        prop = properties.get(name, {})
        if "default" in prop:
            args[name] = prop["default"]
        elif prop.get("enum"):
            args[name] = prop["enum"][0]
        else:
            match prop.get("type", "string"):
                case "string":
                    args[name] = "x" * max(prop.get("minLength", 0), 1)
                case "integer":
                    args[name] = prop.get("minimum", 0)
                case "number":
                    args[name] = prop.get("minimum", 0.0)
                case "boolean":
                    args[name] = True
                case "array":
                    args[name] = []
                case "object":
                    args[name] = _generate_minimal_args(prop)
    return args
