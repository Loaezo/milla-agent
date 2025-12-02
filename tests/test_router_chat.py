"""Tests for the chat router endpoints."""

from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from backend.core.register import register_app
from backend.service.chat import get_milla_agent


@pytest.fixture
def mock_agent():
    """Fixture to provide a mocked agent."""
    agent = AsyncMock()
    agent.chat = AsyncMock(return_value="Test response")
    return agent


@pytest.fixture
def client(mock_agent):
    """Fixture to provide a test client with mocked agent."""
    app = register_app()

    app.dependency_overrides[get_milla_agent] = lambda: mock_agent

    return TestClient(app)


class TestChatRouter:
    """Test suite for chat endpoints."""

    def test_whatsapp_endpoint_missing_body(self, client):
        """Test that endpoint validates required Body parameter."""
        response = client.post("/chat/whatsapp", data={"WaId": "1234567890"})
        assert response.status_code == 422
        assert "Field required" in response.text

    def test_whatsapp_endpoint_missing_waid(self, client):
        """Test that endpoint validates required WaId parameter."""
        response = client.post("/chat/whatsapp", data={"Body": "Hello"})
        assert response.status_code == 422
        assert "Field required" in response.text


    def test_whatsapp_endpoint_calls_agent_with_correct_params(
        self, client, mock_agent
    ):
        """Test that endpoint passes user message and ID to agent correctly."""
        test_body = "Hola"
        test_waid = "549123456789"
        mock_agent.chat = AsyncMock(return_value="Response")

        _ = client.post(
            "/chat/whatsapp",
            data={"Body": test_body, "WaId": test_waid},
        )

        assert mock_agent.chat.called
        assert mock_agent.chat.call_count == 1

        call_args = mock_agent.chat.call_args
        user_query = call_args.kwargs["user_query"]
        assert user_query.user_id == test_waid
        assert user_query.query == test_body

    def test_whatsapp_endpoint_returns_agent_response_in_xml(self, client, mock_agent):
        """Test that agent response is properly wrapped in TwiML XML."""
        agent_message = "Encontré 5 autos disponibles"
        mock_agent.chat = AsyncMock(return_value=agent_message)

        response = client.post(
            "/chat/whatsapp",
            data={"Body": "Buscar autos", "WaId": "1234567890"},
        )

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/xml"
        assert agent_message in response.text
        assert "<Response>" in response.text
        assert "<Message>" in response.text
        assert "</Message>" in response.text
        assert "</Response>" in response.text

    def test_whatsapp_endpoint_handles_agent_exception(self, client, mock_agent):
        """Test that endpoint handles exceptions gracefully when agent fails.

        Currently, the endpoint catches exceptions and logs them but returns empty 200.
        This should be improved to return proper TwiML error responses to Twilio.
        """
        mock_agent.chat = AsyncMock(side_effect=Exception("Agent error"))

        response = client.post(
            "/chat/whatsapp",
            data={"Body": "Test", "WaId": "1234567890"},
        )

        assert response.status_code == 200
        assert response.text in ["", "null"]

    def test_whatsapp_endpoint_handles_special_characters(self, client, mock_agent):
        """Test endpoint correctly processes messages with special characters."""
        message_with_special_chars = "¿Qué autos tienes en $150,000?"
        mock_agent.chat = AsyncMock(return_value="Resultado")

        response = client.post(
            "/chat/whatsapp",
            data={"Body": message_with_special_chars, "WaId": "549123456789"},
        )

        call_args = mock_agent.chat.call_args
        user_query = call_args.kwargs["user_query"]
        assert user_query.query == message_with_special_chars
        assert response.status_code == 200

    def test_whatsapp_endpoint_accepts_various_user_id_formats(
        self, client, mock_agent
    ):
        """Test endpoint handles different user ID formats from WhatsApp."""
        mock_agent.chat = AsyncMock(return_value="Response")

        user_ids = [
            "1234567890",
            "549123456789",
            "test-user-123",
            "user@domain",
        ]

        for user_id in user_ids:
            mock_agent.reset_mock()
            client.post(
                "/chat/whatsapp",
                data={"Body": "Test", "WaId": user_id},
            )

            call_args = mock_agent.chat.call_args
            user_query = call_args.kwargs["user_query"]
            assert user_query.user_id == user_id

    def test_whatsapp_endpoint_processes_empty_body(self, client, mock_agent):
        """Test endpoint processes requests with empty message body."""
        mock_agent.chat = AsyncMock(return_value="Please provide a message")

        response = client.post(
            "/chat/whatsapp",
            data={"Body": "", "WaId": "1234567890"},
        )

        assert response.status_code == 200
        call_args = mock_agent.chat.call_args
        user_query = call_args.kwargs["user_query"]
        assert user_query.query == ""

    def test_whatsapp_endpoint_handles_long_messages(self, client, mock_agent):
        """Test endpoint correctly processes unusually long messages."""
        long_message = "A" * 1000
        mock_agent.chat = AsyncMock(return_value="Response")

        response = client.post(
            "/chat/whatsapp",
            data={"Body": long_message, "WaId": "1234567890"},
        )

        assert response.status_code == 200
        call_args = mock_agent.chat.call_args
        user_query = call_args.kwargs["user_query"]
        assert user_query.query == long_message
        assert len(user_query.query) == 1000

    def test_whatsapp_endpoint_response_format_is_valid_twilio_xml(
        self, client, mock_agent
    ):
        """Test that response conforms to Twilio TwiML specification."""
        mock_agent.chat = AsyncMock(return_value="Test message")

        response = client.post(
            "/chat/whatsapp",
            data={"Body": "Test", "WaId": "1234567890"},
        )

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/xml"
        text = response.text

        assert text.strip().startswith("<?xml") or text.strip().startswith("<Response>")
        assert "<Response>" in text
        assert "</Response>" in text
        assert text.count("<Message>") == text.count("</Message>")
