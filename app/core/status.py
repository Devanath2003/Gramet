from typing import Any

from sqlalchemy.orm import Session

from app.core.db import AuditLog

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "draft": {"checked"},
    "checked": {"pending_approval", "needs_rewrite"},
    "needs_rewrite": {"checked", "pending_approval"},
    "pending_approval": {"approval", "rejected"},
    "approved": {"synced"},
    "synced": {"posted"},
    "rejected": set(),
    "posted": set(),
}

class InvalidTransitionError(ValueError):
    """Raised when a n item attempts a status change disallowed by the state machine."""

def transition(db: Session, item: Any, to_status: str, *, entity: str, actor: str = "system", note: str | None = None, commit: bool = True,) -> AuditLog:
    from_status = item.status
    allowed = ALLOWED_TRANSITIONS.get(from_status, set())
    if to_status not in allowed:
        raise InvalidTransitionError(
            f"Illegal transition for {entity}#{item.id}: '{from_status} -> '{to_status}."
            f"Allowed: {sorted(allowed) or 'none'}"
        )

    item.status = to_status
    audit = AuditLog(
        entity=entity,
        entity_id=item.id,
        from_status=from_status,
        to_status=to_status,
        actor=actor,
        note=note,
                   )

    db.add(audit)
    db.flush()
    if commit:
        db.commit()
    return audit