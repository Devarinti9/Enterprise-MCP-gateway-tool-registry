from __future__ import annotations

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import AuditLog


def record_event(db: Session, *, username: str, role: str, action: str, outcome: str, tool_name: str | None = None, details: str | None = None, latency_ms: float = 0.0, trace_id: str | None = None) -> AuditLog:
    event = AuditLog(username=username, role=role, action=action, tool_name=tool_name, outcome=outcome, details=details, latency_ms=latency_ms, trace_id=trace_id)
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def summary(db: Session) -> dict:
    total = db.query(func.count(AuditLog.id)).scalar() or 0
    success = db.query(func.count(AuditLog.id)).filter(AuditLog.outcome == "success").scalar() or 0
    denied = db.query(func.count(AuditLog.id)).filter(AuditLog.outcome == "denied").scalar() or 0
    failed = db.query(func.count(AuditLog.id)).filter(AuditLog.outcome == "failed").scalar() or 0
    return {"total_events": total, "successful_events": success, "denied_events": denied, "failed_events": failed}
