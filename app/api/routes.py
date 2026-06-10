from __future__ import annotations

import json
import time

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import AuditLog
from app.schemas import AuditSummary, AuditView, LoginRequest, TokenResponse, ToolCallRequest, ToolCallResponse, ToolRegistration, ToolView, UserView
from app.security import User, authenticate, create_token, get_current_user, new_trace_id, require_roles
from app.services.audit import record_event, summary
from app.services.metrics import metrics
from app.services.observability import span
from app.services.rate_limiter import rate_limiter
from app.services.tool_registry import allowed_roles, execute_tool, get_tool, list_tools, register_http_tool, tool_view

router = APIRouter()


@router.get("/health")
def health():
    return {"status": "ok", "service": "enterprise-mcp-gateway"}


@router.get("/metrics", include_in_schema=False)
def prometheus_metrics():
    return Response(content=metrics.render_prometheus(), media_type="text/plain; version=0.0.4")


@router.post("/auth/token", response_model=TokenResponse)
def token(payload: LoginRequest):
    user = authenticate(payload.username, payload.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    encoded, ttl = create_token(user)
    return {"access_token": encoded, "expires_in_seconds": ttl, "role": user.role}


@router.get("/api/v1/users/me", response_model=UserView)
def me(user: User = Depends(get_current_user)):
    return {"username": user.username, "role": user.role}


@router.get("/api/v1/tools", response_model=list[ToolView])
def tools(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return [tool_view(item) for item in list_tools(db)]


@router.post("/api/v1/tools", response_model=ToolView, status_code=201)
def register(payload: ToolRegistration, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    tool = register_http_tool(db, payload)
    record_event(db, username=user.username, role=user.role, action="register_tool", tool_name=tool.name, outcome="success")
    return tool_view(tool)


@router.post("/api/v1/tools/{tool_name}/execute", response_model=ToolCallResponse)
def call_tool(tool_name: str, payload: ToolCallRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    tool = get_tool(db, tool_name)
    trace_id = new_trace_id()
    started = time.perf_counter()
    if user.role not in allowed_roles(tool):
        record_event(db, username=user.username, role=user.role, action="execute_tool", tool_name=tool.name, outcome="denied", details="Role is not authorized", trace_id=trace_id)
        metrics.record_tool_call(tool.name, "denied")
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your role cannot execute this tool")
    if not rate_limiter.allow(f"{user.username}:{tool.name}", tool.rate_limit):
        record_event(db, username=user.username, role=user.role, action="execute_tool", tool_name=tool.name, outcome="denied", details="Rate limit exceeded", trace_id=trace_id)
        metrics.record_tool_call(tool.name, "rate_limited")
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Rate limit exceeded")
    try:
        with span("tool.execute", tool_name=tool.name, username=user.username, role=user.role):
            result = execute_tool(tool, payload.arguments)
        latency_ms = round((time.perf_counter() - started) * 1000, 3)
        record_event(db, username=user.username, role=user.role, action="execute_tool", tool_name=tool.name, outcome="success", latency_ms=latency_ms, trace_id=trace_id)
        metrics.record_tool_call(tool.name, "success")
        return {"tool_name": tool.name, "outcome": "success", "result": result, "latency_ms": latency_ms, "trace_id": trace_id}
    except HTTPException:
        raise
    except Exception as exc:
        latency_ms = round((time.perf_counter() - started) * 1000, 3)
        record_event(db, username=user.username, role=user.role, action="execute_tool", tool_name=tool.name, outcome="failed", details=str(exc)[:500], latency_ms=latency_ms, trace_id=trace_id)
        metrics.record_tool_call(tool.name, "failed")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/api/v1/audit-logs", response_model=list[AuditView])
def audit_logs(limit: int = Query(default=50, ge=1, le=500), db: Session = Depends(get_db), _: User = Depends(require_roles("admin"))):
    return db.query(AuditLog).order_by(AuditLog.id.desc()).limit(limit).all()


@router.get("/api/v1/audit-summary", response_model=AuditSummary)
def audit_summary(db: Session = Depends(get_db), _: User = Depends(require_roles("admin"))):
    return summary(db)


@router.get("/.well-known/oauth-protected-resource")
def protected_resource_metadata():
    return {"resource": "/mcp", "authorization_servers": ["/auth/token"], "scopes_supported": ["mcp:tools", "mcp:audit"]}


@router.get("/mcp/tools/list")
def mcp_tools_list(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return {"tools": [tool_view(item) for item in list_tools(db)]}


@router.post("/mcp/tools/call")
def mcp_tools_call(tool_name: str, payload: ToolCallRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return call_tool(tool_name=tool_name, payload=payload, db=db, user=user)
