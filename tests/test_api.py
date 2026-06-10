from __future__ import annotations

import os
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///./test_gateway.db"
os.environ["JWT_SECRET"] = "test-secret"
os.environ["REDIS_ENABLED"] = "false"

from fastapi.testclient import TestClient
from app.main import app

DB_PATH = Path("test_gateway.db")


def login(client: TestClient, username: str, password: str) -> str:
    response = client.post("/auth/token", json={"username": username, "password": password})
    assert response.status_code == 200
    return response.json()["access_token"]


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_health_and_tools():
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        token = login(client, "viewer", "viewer123")
        response = client.get("/api/v1/tools", headers=auth(token))
        assert response.status_code == 200
        assert any(tool["name"] == "calculator" for tool in response.json())


def test_developer_can_execute_calculator():
    with TestClient(app) as client:
        token = login(client, "developer", "developer123")
        response = client.post("/api/v1/tools/calculator/execute", headers=auth(token), json={"arguments": {"expression": "8 * (4 + 1)"}})
        assert response.status_code == 200
        assert response.json()["result"]["result"] == 40


def test_viewer_cannot_execute_calculator():
    with TestClient(app) as client:
        token = login(client, "viewer", "viewer123")
        response = client.post("/api/v1/tools/calculator/execute", headers=auth(token), json={"arguments": {"expression": "2 + 2"}})
        assert response.status_code == 403


def test_admin_can_read_audit_summary():
    with TestClient(app) as client:
        token = login(client, "admin", "admin123")
        response = client.get("/api/v1/audit-summary", headers=auth(token))
        assert response.status_code == 200
        assert "total_events" in response.json()


def test_admin_can_register_allowlisted_http_tool_and_use_mcp_list_facade():
    with TestClient(app) as client:
        token = login(client, "admin", "admin123")
        name = "httpbin_demo_tool"
        response = client.post(
            "/api/v1/tools",
            headers=auth(token),
            json={
                "name": name,
                "description": "Demo allowlisted HTTP tool used to validate secure registry operations.",
                "kind": "http",
                "endpoint": "https://httpbin.org/get",
                "http_method": "GET",
                "allowed_roles": ["admin", "developer"],
                "rate_limit": 10,
            },
        )
        assert response.status_code in (201, 409)
        listed = client.get("/mcp/tools/list", headers=auth(token))
        assert listed.status_code == 200
        assert any(tool["name"] == name for tool in listed.json()["tools"])


def test_metrics_endpoint_exposes_tool_counter():
    with TestClient(app) as client:
        token = login(client, "developer", "developer123")
        response = client.post("/api/v1/tools/gateway_health/execute", headers=auth(token), json={"arguments": {}})
        assert response.status_code == 200
        metrics_response = client.get("/metrics")
        assert metrics_response.status_code == 200
        assert "mcp_gateway_tool_calls_total" in metrics_response.text
