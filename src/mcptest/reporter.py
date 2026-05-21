"""Output formatting for test results."""

import dataclasses
import json
import xml.etree.ElementTree as ET
from pathlib import Path

from rich.console import Console
from rich.table import Table

from .models import SuiteResult, TestStatus

console = Console()

STATUS_ICONS = {
    TestStatus.PASSED:  "[green]✓[/green]",
    TestStatus.FAILED:  "[red]✗[/red]",
    TestStatus.ERROR:   "[red]![/red]",
    TestStatus.SKIPPED: "[dim]○[/dim]",
}


def print_results(result: SuiteResult, json_output: bool = False):
    if json_output:
        console.print_json(json.dumps(result.model_dump(), default=str))
        return

    table = Table(title=f"mcptest — {result.suite_name}", show_lines=False)
    table.add_column("", width=2)
    table.add_column("Test", style="bold")
    table.add_column("Tool", style="dim")
    table.add_column("Time", justify="right")
    table.add_column("Assertions", justify="right")

    for r in result.results:
        table.add_row(
            STATUS_ICONS[r.status], r.test_name, r.tool_name,
            f"{r.duration_ms:.0f}ms",
            f"{r.assertions_passed}/{r.assertions_total}" if r.assertions_total else "",
        )
        if r.failure_message:
            table.add_row("", f"  [red]{r.failure_message}[/red]", "", "", "")
        if r.error:
            table.add_row("", f"  [red]{r.error}[/red]", "", "", "")

    console.print()
    console.print(table)

    parts = []
    if result.passed:
        parts.append(f"[green]{result.passed} passed[/green]")
    if result.failed:
        parts.append(f"[red]{result.failed} failed[/red]")
    if result.errors:
        parts.append(f"[red]{result.errors} errors[/red]")
    if result.skipped:
        parts.append(f"[dim]{result.skipped} skipped[/dim]")
    parts.append(f"[dim]{result.duration_ms:.0f}ms[/dim]")
    console.print(f"\n  {' · '.join(parts)}\n")


def print_audit_results(result, json_output: bool = False):
    if json_output:
        console.print_json(json.dumps(dataclasses.asdict(result), default=str))
        return

    console.print(f"\n[bold]Audit:[/bold] {result.server}")
    console.print(f"  Tools found: {result.tools_found}  Mode: {result.mode}")
    if result.schema_issues:
        for issue in result.schema_issues:
            sev = issue["severity"]
            color = {"error": "red", "warn": "yellow", "info": "dim"}.get(sev, "white")
            console.print(f"  [{color}][{sev}][/{color}] {issue['tool']}: {issue['issue']}")
    else:
        console.print("  [green]No schema issues found[/green]")
    if result.mode == "smoke":
        console.print(f"  Smoke: {result.tools_succeeded} succeeded, "
                      f"{result.tools_errored} errored")
    console.print()


def print_health_results(result, json_output: bool = False):
    if json_output:
        console.print_json(json.dumps(dataclasses.asdict(result), default=str))
        return

    console.print(f"\n[bold]Health check[/bold]  Grade: [bold]{result.grade}[/bold]")
    for c in result.details:
        color = {"pass": "green", "fail": "red", "warn": "yellow"}.get(c["status"], "white")
        icon = {"pass": "✓", "fail": "✗", "warn": "!"}.get(c["status"], "?")
        console.print(f"  [{color}]{icon}[/{color}] {c['message']}")
    console.print()


def write_junit_xml(result: SuiteResult, path: Path):
    suite_el = ET.Element("testsuite", {
        "name": result.suite_name,
        "tests": str(result.total),
        "failures": str(result.failed),
        "errors": str(result.errors),
        "skipped": str(result.skipped),
        "time": f"{result.duration_ms / 1000:.3f}",
    })

    for r in result.results:
        case_el = ET.SubElement(suite_el, "testcase", {
            "name": r.test_name,
            "classname": r.tool_name,
            "time": f"{r.duration_ms / 1000:.3f}",
        })
        if r.status == TestStatus.FAILED:
            ET.SubElement(case_el, "failure", {"message": r.failure_message or ""})
        elif r.status == TestStatus.ERROR:
            ET.SubElement(case_el, "error", {"message": r.error or ""})
        elif r.status == TestStatus.SKIPPED:
            ET.SubElement(case_el, "skipped")

    tree = ET.ElementTree(suite_el)
    ET.indent(tree, space="  ")
    tree.write(str(path), xml_declaration=True, encoding="utf-8")
    console.print(f"  [dim]JUnit XML written to {path}[/dim]")
