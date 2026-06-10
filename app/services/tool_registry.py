from __future__ import annotations

import json
from urllib.parse import urlparse

import httpx
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings
from app.models import ToolRecord
from app.schemas import ToolRegistration
from app.services.tools import BUILTIN_HANDLERS, BUILTIN_TOOL_METADATA


def allowed_roles(tool: ToolRecord) -> list[str]:
    return list(json.loads(tool.allowed_roles_json))


def tool_view(tool: ToolRecord) -> dict:
    return {
        "name": tool.name,
        "description": tool.description,
        "kind": tool.kind,
        "endpoint": tool.endpoint,
        "http_method": tool.http_method,
        "allowed_roles": allowed_roles(tool),
        "rate_limit": tool.rate_limit,
        "enabled": tool.enabled,
    }


def seed_builtin_tools(db: Session) -> None:
    for item in BUILTIN_TOOL_METADATA:
        exists = db.query(ToolRecord).filter(ToolRecord.name == item["name"]).first()
        if exists:
            continue
        db.add(ToolRecord(
            name=item["name"],
            description=item["description"],
            kind="builtin",
            allowed_roles_json=json.dumps(item["allowed_roles"]),
            rate_limit=item["rate_limit"],
            enabled=True,
        ))
    db.commit()


def list_tools(db: Session) -> list[ToolRecord]:
    return db.query(ToolRecord).order_by(ToolRecord.name).all()


def get_tool(db: Session, name: str) -> ToolRecord:
    tool = db.query(ToolRecord).filter(ToolRecord.name == name).first()
    if not tool or not tool.enabled:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tool not found or disabled")
    return tool


def register_http_tool(db: Session, payload: ToolRegistration) -> ToolRecord:
    if db.query(ToolRecord).filter(ToolRecord.name == payload.name).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Tool name already exists")
    hostname = urlparse(str(payload.endpoint)).hostname or ""
    if hostname not in settings.external_http_allowlist:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Endpoint host is not allowlisted: {hostname}")
    tool = ToolRecord(
        name=payload.name,
        description=payload.description,
        kind="http",
        endpoint=str(payload.endpoint),
        http_method=payload.http_method,
        allowed_roles_json=json.dumps(payload.allowed_roles),
        rate_limit=payload.rate_limit,
        enabled=True,
    )
    db.add(tool)
    db.commit()
    db.refresh(tool)
    return tool


def execute_tool(tool: ToolRecord, arguments: dict) -> dict:
    if tool.kind == "builtin":
        handler = BUILTIN_HANDLERS.get(tool.name)
        if not handler:
            raise ValueError("Builtin tool handler is missing")
        return handler(arguments)
    if tool.kind == "http" and tool.endpoint:
        hostname = urlparse(tool.endpoint).hostname or ""
        if hostname not in settings.external_http_allowlist:
            raise ValueError("Endpoint host is no longer allowlisted")
        with httpx.Client(timeout=10.0, follow_redirects=False) as client:
            if tool.http_method == "POST":
                response = client.post(tool.endpoint, json=arguments)
            else:
                response = client.get(tool.endpoint, params=arguments)
            response.raise_for_status()
            content_type = response.headers.get("content-type", "")
            return response.json() if "json" in content_type else {"text": response.text[:2000]}
    raise ValueError("Unsupported tool kind")
