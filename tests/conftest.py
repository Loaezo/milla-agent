"""Pytest configuration and shared fixtures."""

import os

import pytest


@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """Set up test environment variables before any tests run."""
    os.environ.setdefault("TOOL_VALUES_URL", "http://localhost:8000/values")
    os.environ.setdefault("LOG_LEVEL", "INFO")
    os.environ.setdefault("LLM_API_KEY", "sk-test-mock-key")
    os.environ.setdefault("LLM_MODEL", "mock-model")
