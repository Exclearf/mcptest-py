"""Test runner — executes test suites and collects results."""

import asyncio
import time

from .assertions import TestAssertionError, evaluate_assertion
from .client import MCPTestClient
from .models import SuiteResult, TestResult, TestStatus, TestSuite


async def run_suite(suite: TestSuite) -> SuiteResult:
    results: list[TestResult] = []
    suite_start = time.monotonic()

    for test in suite.tests:
        if test.skip:
            results.append(TestResult(
                test_name=test.name, tool_name=test.tool, status=TestStatus.SKIPPED,
            ))
            continue
        results.append(await _run_test(suite, test))

    duration = (time.monotonic() - suite_start) * 1000
    return SuiteResult(
        suite_name=suite.name,
        results=results,
        total=len(results),
        passed=sum(1 for r in results if r.status == TestStatus.PASSED),
        failed=sum(1 for r in results if r.status == TestStatus.FAILED),
        errors=sum(1 for r in results if r.status == TestStatus.ERROR),
        skipped=sum(1 for r in results if r.status == TestStatus.SKIPPED),
        duration_ms=duration,
    )


async def _run_test(suite: TestSuite, test) -> TestResult:
    # Fresh connection per test — isolates state and prevents a crashed server
    # from contaminating subsequent test results.
    async with MCPTestClient(
        command=suite.server.command,
        url=suite.server.url,
        env=suite.server.env or None,
    ) as client:
        try:
            call_result = await asyncio.wait_for(
                client.call_tool(test.tool, test.input), timeout=test.timeout,
            )
        except TimeoutError:
            return TestResult(
                test_name=test.name, tool_name=test.tool,
                status=TestStatus.ERROR, error=f"Timeout after {test.timeout}s",
            )
        except Exception as e:
            return TestResult(
                test_name=test.name, tool_name=test.tool,
                status=TestStatus.ERROR, error=str(e),
            )

    passed = 0
    total = len(test.assert_)
    failure_msg = None

    for assertion in test.assert_:
        try:
            evaluate_assertion(call_result, assertion)
            passed += 1
        except TestAssertionError as e:
            failure_msg = str(e)
            break

    return TestResult(
        test_name=test.name,
        tool_name=test.tool,
        status=TestStatus.PASSED if passed == total else TestStatus.FAILED,
        duration_ms=call_result.duration_ms,
        assertions_passed=passed,
        assertions_total=total,
        failure_message=failure_msg,
    )
