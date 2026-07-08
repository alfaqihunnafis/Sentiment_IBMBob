"""
tests/test_feedback_endpoint.py
--------------------------------
Integration tests for the POST /api/v1/analyze-feedback endpoint.
Uses FastAPI's TestClient (HTTPX-based) – no live server required.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_happy_path():
    response = client.post(
        "/api/v1/analyze-feedback",
        json={"text": "Aplikasi ini sangat membantu, UI-nya bersih dan cepat.", "source": "AppStore"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "sentimen" in body["result"]
    assert "urgensi" in body["result"]
    assert isinstance(body["result"]["aspek"], list)
    assert "latency_ms" in body["meta"]


def test_pii_detection_flagged():
    response = client.post(
        "/api/v1/analyze-feedback",
        json={"text": "Tolong hubungi saya di 08129876543 atau test@mail.com", "source": "Ticket"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["pii_detected"] is True


def test_empty_text_rejected():
    response = client.post(
        "/api/v1/analyze-feedback",
        json={"text": "   ", "source": "AppStore"},
    )
    assert response.status_code == 422  # Pydantic validation error


def test_text_too_short_rejected():
    response = client.post(
        "/api/v1/analyze-feedback",
        json={"text": "ok"},
    )
    assert response.status_code == 422


def test_liveness_probe():
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json()["status"] == "alive"


def test_readiness_probe():
    response = client.get("/readyz")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"
