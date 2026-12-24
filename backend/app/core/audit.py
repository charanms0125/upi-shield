from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.core.masking import mask_sensitive_text
from app.database.models import AuditLog, Notification, User


def _sanitize_details(details: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Strip sensitive keys and mask string values before storing audit metadata."""
    if not details:
        return {}
    blocked = {"password", "hashed_password", "otp", "pin", "token", "secret", "api_key", "authorization"}
    cleaned: Dict[str, Any] = {}
    for k, v in details.items():
        if k.lower() in blocked:
            cleaned[k] = "[REDACTED]"
        elif isinstance(v, str):
            cleaned[k] = mask_sensitive_text(v, max_len=200)
        else:
            cleaned[k] = v
    return cleaned


def log_audit_event(
    db: Session,
    action: str,
    actor: Optional[User] = None,
    actor_email: Optional[str] = None,
    target_type: Optional[str] = None,
    target_id: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
) -> None:
    """Persist an immutable audit log entry safely without breaking caller flow."""
    try:
        entry = AuditLog(
            actor_user_id=actor.id if actor else None,
            actor_email=actor.email if actor else actor_email,
            actor_role=actor.role if actor else ("anonymous" if not actor_email else "user"),
            action=action,
            target_type=target_type,
            target_id=str(target_id) if target_id is not None else None,
            details=_sanitize_details(details),
            ip_address=ip_address,
        )
        db.add(entry)
        db.commit()
    except Exception as exc:
        db.rollback()
        print(f"[AuditLog] Write error: {type(exc).__name__}")


def create_notification(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    severity: str = "INFO",
    related_type: Optional[str] = None,
    related_id: Optional[str] = None,
) -> None:
    """Create an in-app notification for a specific user."""
    try:
        notif = Notification(
            user_id=user_id,
            title=title[:200],
            message=message[:600],
            severity=severity,
            related_type=related_type,
            related_id=str(related_id) if related_id is not None else None,
        )
        db.add(notif)
        db.commit()
    except Exception as exc:
        db.rollback()
        print(f"[Notification] Write error: {type(exc).__name__}")
