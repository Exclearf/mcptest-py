"""Server health check -- verifies initialization, tools, and schema quality.

Not a full protocol compliance validator. Covers: can the server start,
list tools, and are the schemas reasonable? Graded A-F.
"""

from collections import Counter
from dataclasses import dataclass, field

from .client import MCPTestClient


@dataclass
class HealthResult:
    checks_passed: int = 0
    checks_failed: int = 0
    checks_warned: int = 0
    details: list[dict] = field(default_factory=list)
    grade: str = "?"


async def check_health(
    command: str | None = None,
    url: str | None = None,
    strict: bool = False,
    env: dict[str, str] | None = None,
) -> HealthResult:
    checks: list[dict] = []

    try:
        async with MCPTestClient(command=command, url=url, env=env) as client:
            checks.append({"check": "initialization", "status": "pass",
                           "message": "Server initialized successfully"})

            try:
                tools = await client.list_tools()
                checks.append({"check": "list_tools", "status": "pass",
                               "message": f"Listed {len(tools)} tools"})
            except Exception as e:
                checks.append({"check": "list_tools", "status": "fail",
                               "message": f"list_tools failed: {e}"})
                tools = []

            names = []
            for tool in tools:
                names.append(tool["name"])
                if not tool.get("description"):
                    status = "fail" if strict else "warn"
                    checks.append({"check": "tool_description", "status": status,
                                   "message": f"Tool '{tool['name']}' has no description"})
                schema = tool.get("inputSchema", {})
                if schema and schema.get("type") != "object":
                    checks.append({
                        "check": "input_schema_type", "status": "fail",
                        "message": f"Tool '{tool['name']}' inputSchema.type must be 'object'",
                    })

            dupes = [n for n, count in Counter(names).items() if count > 1]
            if dupes:
                checks.append({"check": "unique_names", "status": "fail",
                               "message": f"Duplicate tool names: {dupes}"})
            elif names:
                checks.append({"check": "unique_names", "status": "pass",
                               "message": f"All {len(names)} tool names unique"})

    except Exception as e:
        checks.append({"check": "initialization", "status": "fail",
                       "message": f"Server failed to start: {e}"})

    passed = sum(1 for c in checks if c["status"] == "pass")
    failed = sum(1 for c in checks if c["status"] == "fail")
    warned = sum(1 for c in checks if c["status"] == "warn")
    total = len(checks)
    fail_pct = failed / total if total else 0
    grade = (
        "A" if failed == 0 and warned == 0 else
        "B" if failed == 0 else
        "C" if fail_pct < 0.2 else
        "D" if fail_pct < 0.5 else "F"
    )

    return HealthResult(
        checks_passed=passed, checks_failed=failed, checks_warned=warned,
        details=checks, grade=grade,
    )
