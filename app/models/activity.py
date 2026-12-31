from datetime import datetime

from sqlalchemy import Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Created, UTCDateTime
from app.models.account import User
from app.models.common import Base, enum_type, fk, pk
from app.models.enums import ApplicationStatus, NotificationType, ReferenceKind


class Notification(Created, Base):
    __tablename__ = "notifications"
    __table_args__ = (Index(None, "user_id", "created_at"), Index(None, "user_id", "read_at"))

    id: Mapped[int] = pk()
    user_id: Mapped[int] = fk("users.id")
    type: Mapped[NotificationType] = mapped_column(enum_type(NotificationType))
    title: Mapped[str] = mapped_column(String(150))
    body: Mapped[str] = mapped_column(String(800))
    route: Mapped[str | None] = mapped_column(String(150))
    actor_id: Mapped[int | None] = fk("users.id", "SET NULL", index=True)
    post_id: Mapped[int | None] = fk("posts.id", index=True)
    application_status: Mapped[ApplicationStatus | None] = mapped_column(enum_type(ApplicationStatus))
    read_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    user: Mapped[User] = relationship(foreign_keys=[user_id])


class NotificationPreference(Base):
    """Une ligne seulement quand l'utilisateur change un réglage ; activé par défaut."""

    __tablename__ = "notification_preferences"

    user_id: Mapped[int] = fk("users.id", primary_key=True)
    type: Mapped[NotificationType] = mapped_column(enum_type(NotificationType), primary_key=True)
    enabled: Mapped[bool] = mapped_column(default=True)


class ActivityEvent(Created, Base):
    """Journal : actions des membres et de l'administrateur (actor_id)."""

    __tablename__ = "activity_events"
    __table_args__ = (Index(None, "created_at"), Index(None, "category", "created_at"))

    id: Mapped[int] = pk()
    category: Mapped[str] = mapped_column(String(30))
    type: Mapped[str] = mapped_column(String(40))
    user_id: Mapped[int | None] = fk("users.id", "SET NULL", index=True)  # compte concerné
    actor_id: Mapped[int | None] = fk("users.id", "SET NULL", index=True)  # auteur de l'action
    description: Mapped[str] = mapped_column(String(800))


class ReferenceValue(Base):
    """Listes modifiables par l'administrateur : secteurs, villes, contrats."""

    __tablename__ = "reference_values"
    __table_args__ = (UniqueConstraint("kind", "label"),)

    id: Mapped[int] = pk()
    kind: Mapped[ReferenceKind] = mapped_column(enum_type(ReferenceKind))
    label: Mapped[str] = mapped_column(String(80))
    position: Mapped[int] = mapped_column(default=0)
