"""Notifications, journal d'activité et listes de référence."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import invalid
from app.models import ActivityEvent, Notification, NotificationPreference, ReferenceValue, User
from app.models.enums import AccountStatus, NotificationType, ReferenceKind, Role


def clip(value: str, size: int) -> str:
    return value if len(value) <= size else value[: size - 1] + "…"


def notify(
    db: Session,
    user_id: int,
    type: NotificationType,
    title: str,
    body: str,
    *,
    route: str | None = None,
    actor_id: int | None = None,
    post_id: int | None = None,
    application_status=None,
) -> None:
    preference = db.get(NotificationPreference, (user_id, type))
    if preference is not None and not preference.enabled:
        return
    db.add(
        Notification(
            user_id=user_id, type=type, title=clip(title, 150), body=clip(body, 800), route=route,
            actor_id=actor_id, post_id=post_id, application_status=application_status,
        )
    )


def notify_admins(db: Session, title: str, body: str, **kwargs) -> None:
    for admin_id in db.scalars(
        select(User.id).where(User.role == Role.admin, User.status == AccountStatus.active)
    ):
        notify(db, admin_id, NotificationType.admin, title, body, **kwargs)


def log(db: Session, category: str, type: str, user_id: int | None, description: str, actor_id: int | None = None):
    db.add(
        ActivityEvent(
            category=category, type=type, user_id=user_id,
            actor_id=actor_id if actor_id is not None else user_id,
            description=clip(description, 800),
        )
    )


def reference_list(db: Session, kind: ReferenceKind) -> list[str]:
    return list(
        db.scalars(
            select(ReferenceValue.label)
            .where(ReferenceValue.kind == kind)
            .order_by(ReferenceValue.position, ReferenceValue.id)
        )
    )


def check_reference(db: Session, kind: ReferenceKind, value: str, field: str) -> None:
    if value not in reference_list(db, kind):
        raise invalid(field, "Valeur absente de la liste de référence.")
