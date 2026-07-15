from __future__ import annotations

from app.core.database import utc_now
from app.models.audit_log import AuditLog


def log_admin_action(db, *, admin_id: int, action: str, entity_type: str, entity_id: int, details: dict) -> AuditLog:
    audit_log = AuditLog(
        admin_id=admin_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
        created_at=utc_now(),
    )
    db.add(audit_log)
    db.flush()
    return audit_log
