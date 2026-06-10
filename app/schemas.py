from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, HttpUrl


Role = Literal["admin", "developer", "viewer"]


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_seconds: int
    role: Role


class UserView(BaseModel):
    username: str
    role: Role


class ToolRegistration(BaseModel):
    name: str = Field(pattern=r"^[a-z][a-z0-9_]{2,99}$")
    description: str = Field(min_length=10, max_length=500)
    kind: Literal["http"] = "http"
    endpoint: HttpUrl
    http_method: Literal["GET", "POST"] = "GET"
    allowed_roles: list[Role] = Field(default_factory=lambda: ["admin", "developer"])
    rate_limit: int = Field(default=30, ge=1, le=1000)


class ToolView(BaseModel):
    name: str
    description: str
    kind: str
    endpoint: str | None
    http_method: str | None
    allowed_roles: list[str]
    rate_limit: int
    enabled: bool


class ToolCallRequest(BaseModel):
    arguments: dict[str, Any] = Field(default_factory=dict)


class ToolCallResponse(BaseModel):
    tool_name: str
    outcome: str
    result: Any
    latency_ms: float
    trace_id: str
    cached: bool = False


class AuditView(BaseModel):
    id: int
    username: str
    role: str
    action: str
    tool_name: str | None
    outcome: str
    details: str | None
    latency_ms: float
    trace_id: str | None
    created_at: datetime


class AuditSummary(BaseModel):
    total_events: int
    successful_events: int
    denied_events: int
    failed_events: int
