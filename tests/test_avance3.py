"""Pruebas básicas del Avance 3 para Eventia."""

import asyncio
from fastapi.testclient import TestClient

from backend.main import app
from mcp_client.client import run_mcp_flow_for_message


client = TestClient(app)


def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data.get("status") == "ok"


def test_mcp_flow_packages_and_reservations():
    results = asyncio.run(
        run_mcp_flow_for_message(
            message="Muéstrame los paquetes disponibles y mis reservaciones",
            user_id="1",
            user_role="client",
        )
    )
    tool_names = [r["tool"] for r in results]
    assert "get_packages" in tool_names
    assert "get_reservations" in tool_names


def test_sandbox_payment_requires_auth():
    res = client.post(
        "/payments/sandbox/confirm",
        json={
            "session_id": "cs_test_sandbox_123",
            "user_id": "1",
            "plan_code": "premium_monthly",
        },
    )
    assert res.status_code in (401, 403)