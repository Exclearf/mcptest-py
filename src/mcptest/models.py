"""Data models for test suites, cases, and results."""

from enum import StrEnum

from pydantic import BaseModel


class AssertionType(StrEnum):
    STATUS = "status"
    RESULT_TYPE = "result.type"
    RESULT_LENGTH = "result.length"
    CONTAINS = "contains"
    MATCHES = "matches"
    SCHEMA = "schema"
    ERROR_CODE = "error.code"


class Assertion(BaseModel):
    type: str
    expected: str | int | float | bool | dict


class TestCase(BaseModel):
    name: str
    tool: str
    input: dict = {}
    assert_: list[dict] = []
    skip: bool = False
    timeout: float = 30.0


class ServerConfig(BaseModel):
    command: str | list[str] | None = None
    url: str | None = None
    env: dict[str, str] = {}

    def validate_connection(self):
        if not self.command and not self.url:
            raise ValueError("Server config must have either 'command' (stdio) or 'url' (HTTP)")


class TestSuite(BaseModel):
    server: ServerConfig
    tests: list[TestCase]
    name: str = "default"


class TestStatus(StrEnum):
    PASSED = "passed"
    FAILED = "failed"
    ERROR = "error"
    SKIPPED = "skipped"


class TestResult(BaseModel):
    test_name: str
    tool_name: str
    status: TestStatus
    duration_ms: float = 0
    assertions_passed: int = 0
    assertions_total: int = 0
    failure_message: str | None = None
    error: str | None = None


class SuiteResult(BaseModel):
    suite_name: str
    results: list[TestResult]
    total: int = 0
    passed: int = 0
    failed: int = 0
    errors: int = 0
    skipped: int = 0
    duration_ms: float = 0
