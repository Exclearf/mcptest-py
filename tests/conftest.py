"""Shared fixtures for mcptest tests."""

import sys
from pathlib import Path

import pytest

ECHO_SERVER = str(Path(__file__).parent / "fixtures" / "echo_server.py")
STATEFUL_SERVER = str(Path(__file__).parent / "fixtures" / "stateful_server.py")


@pytest.fixture
def echo_cmd():
    return f"{sys.executable} {ECHO_SERVER}"


@pytest.fixture
def stateful_cmd():
    return f"{sys.executable} {STATEFUL_SERVER}"
