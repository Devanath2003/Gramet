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

def transition(db: Session, item: Any, to_status: str, *, entity: str, actor: str = "system", note: str | )