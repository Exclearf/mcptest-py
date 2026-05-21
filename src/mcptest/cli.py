"""CLI entry point for mcptest."""

import asyncio
from pathlib import Path

import click
from rich.console import Console

from .audit import audit_server
from .checker import check_health
from .loader import load_suite
from .reporter import print_audit_results, print_health_results, print_results, write_junit_xml
from .runner import run_suite

console = Console()


def connection_options(f):
    f = click.option("-c", "--command", help="Server command (stdio transport)")(f)
    f = click.option("-u", "--url", help="Server URL (Streamable HTTP transport)")(f)
    return f


@click.group()
@click.version_option()
def main():
    """mcptest — automated testing for MCP servers."""


@main.command()
@click.option("-f", "--file", type=click.Path(exists=True), help="Test file path")
@click.option("--no-fail", "no_fail", is_flag=True,
              help="Exit 0 even if tests fail (overrides default)")
@click.option("--json", "json_output", is_flag=True, help="JSON output")
@click.option("--junit", type=click.Path(), help="Write JUnit XML report to file")
def run(file, no_fail, json_output, junit):
    """Run test suite against an MCP server."""
    suite = load_suite(Path(file) if file else None)
    result = asyncio.run(run_suite(suite))
    print_results(result, json_output=json_output)

    if junit:
        write_junit_xml(result, Path(junit))

    if not no_fail and (result.failed > 0 or result.errors > 0):
        raise SystemExit(1)


@main.command()
@connection_options
@click.option("-f", "--file", "file", type=click.Path(exists=True),
              help="Load server config from YAML's server: block")
@click.option("--timeout", default=10.0, show_default=True, help="Timeout per tool call (seconds)")
@click.option("--mode", type=click.Choice(["schema", "smoke"]), default="schema", show_default=True,
              help="schema=lint only, smoke=also call tools (may trigger side effects)")
def audit(command, url, file, timeout, mode):
    """Auto-discover tools and check schema quality."""
    if not command and not url and file:
        suite = load_suite(Path(file))
        command = suite.server.command
        url = suite.server.url
    result = asyncio.run(audit_server(command=command, url=url, timeout=timeout, mode=mode))
    print_audit_results(result)


@main.command()
@connection_options
@click.option("-f", "--file", "file", type=click.Path(exists=True),
              help="Load server config from YAML's server: block")
@click.option("--strict", is_flag=True, help="Treat warnings as errors")
def check(command, url, file, strict):
    """Check server health: initialization, tools, schema quality (A-F grade)."""
    if not command and not url and file:
        suite = load_suite(Path(file))
        command = suite.server.command
        url = suite.server.url
    result = asyncio.run(check_health(command=command, url=url, strict=strict))
    print_health_results(result)


@main.command()
@connection_options
@click.option("-o", "--output", default="mcptest.yml", show_default=True, help="Output file")
def init(command, url, output):
    """Generate a mcptest.yml skeleton from the server's tool schemas."""
    # Phase 4 — connect, list tools, write YAML scaffold
    console.print("[yellow]mcptest init is not yet implemented.[/yellow]")
    raise SystemExit(1)
