"""Tests for the health check router."""

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    """Fixture to provide a test client."""
    from backend.core.register import register_app

    app = register_app()
    return TestClient(app)


class TestHealthRouter:
    """Test suite for health check endpoint."""

    def test_health_check(self, client):
        """Test health check endpoint returns 200 with ok status."""
        response = client.get("/health/")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    def test_health_check_content_type(self, client):
        """Test health check endpoint returns JSON content type."""
        response = client.get("/health/")
        assert response.headers["content-type"] == "application/json"

    def test_health_endpoint_accessible(self, client):
        """Test that health endpoint is accessible without authentication."""
        response = client.get("/health/")
        assert response.status_code == 200

    def test_health_check_response_keys(self, client):
        """Test that health check response contains expected keys."""
        response = client.get("/health/")
        data = response.json()
        assert "status" in data
        assert isinstance(data["status"], str)
        assert data["status"] == "ok"
