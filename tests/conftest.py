"""Shared fixtures for mcptest tests."""

import sys
from pathlib import Path

import pytest

ECHO_SERVER = str(Path(__file__).parent / "fixtures" / "echo_server.py")


@pytest.fixture
def echo_cmd():
    """Command to launch the echo fixture server using the active Python interpreter."""
    return f"{sys.executable} {ECHO_SERVER}"
