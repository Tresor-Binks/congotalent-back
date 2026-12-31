from datetime import date, datetime

from sqlalchemy import CheckConstraint, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Created, Timestamps, UTCDateTime
from app.models.account import CompanyProfile, StoredFile, User
from app.models.common import Base, enum_type, fk, pk
from app.models.enums import ApplicationStatus, ModerationStatus, PostStatus, PostType, ReportStatus


class Post(Timestamps, Base):
    """Les trois publications : offre d'entreprise (type=offer, company_id renseigné),
    offre personnelle (type=offer, company_id nul) et demande d'emploi (type=request)."""

    __tablename__ = "posts"
    __table_args__ = (
        CheckConstraint("salary_min IS NULL OR salary_max IS NULL OR salary_min <= salary_max", name="salary"),
        CheckConstraint("positions >= 1", name="positions"),
        Index(None, "status", "moderation_status", "created_at"),
        Index(None, "type", "status", "created_at"),
        Index(None, "city", "status"),
        Index(None, "sector", "status"),
        Index(None, "author_id", "created_at"),
    )

    id: Mapped[int] = pk()
    type: Mapped[PostType] = mapped_column(enum_type(PostType))
    author_id: Mapped[int] = fk("users.id")
    company_id: Mapped[int | None] = fk("companies.id", index=True)
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text)
    sector: Mapped[str] = mapped_column(String(80))
    city: Mapped[str] = mapped_column(String(80))
    location: Mapped[str] = mapped_column(String(150), default="")
    contract: Mapped[str] = mapped_column(String(60))
    experience: Mapped[str] = mapped_column(String(60))
    salary_min: Mapped[int | None]
    salary_max: Mapped[int | None]
    views: Mapped[int] = mapped_column(default=0)
    status: Mapped[PostStatus] = mapped_column(enum_type(PostStatus), default=PostStatus.active)
    moderation_status: Mapped[ModerationStatus] = mapped_column(
        enum_type(ModerationStatus), default=ModerationStatus.visible
    )
    moderation_reason: Mapped[str] = mapped_column(String(500), default="")
    moderated_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    moderated_by_id: Mapped[int | None] = fk("users.id", "SET NULL")
    qualifications: Mapped[str] = mapped_column(Text, default="")
    responsibilities: Mapped[str] = mapped_column(Text, default="")
    benefits: Mapped[str] = mapped_column(Text, default="")
    contact: Mapped[str] = mapped_column(Text, default="")
    deadline: Mapped[date | None]
    positions: Mapped[int] = mapped_column(default=1)
    study_level: Mapped[str] = mapped_column(String(60), default="")
    # Champs propres aux demandes d'emploi.
    background: Mapped[str] = mapped_column(Text, default="")
    education: Mapped[str] = mapped_column(String(200), default="")
    mobility: Mapped[str] = mapped_column(String(150), default="")
    availability: Mapped[str] = mapped_column(String(60), default="")
    cv_file_id: Mapped[int | None] = fk("files.id", "SET NULL")
    published_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    author: Mapped[User] = relationship(foreign_keys=[author_id])
    company: Mapped[CompanyProfile | None] = relationship()
    cv: Mapped[StoredFile | None] = relationship()
    skill_rows: Mapped[list["PostSkill"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, order_by="PostSkill.position"
    )

    @property
    def is_offer(self) -> bool:
        return self.type == PostType.offer

    @property
    def skills(self) -> list[str]:
        return [s.name for s in self.skill_rows]


class PostSkill(Base):
    __tablename__ = "post_skills"

    post_id: Mapped[int] = fk("posts.id", primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(String(80))


class PostLike(Created, Base):
    __tablename__ = "post_likes"

    user_id: Mapped[int] = fk("users.id", primary_key=True)
    post_id: Mapped[int] = fk("posts.id", primary_key=True, index=True)


class Favorite(Created, Base):
    __tablename__ = "favorites"

    user_id: Mapped[int] = fk("users.id", primary_key=True)
    post_id: Mapped[int] = fk("posts.id", primary_key=True, index=True)


class Comment(Created, Base):
    __tablename__ = "comments"
    __table_args__ = (Index(None, "post_id", "created_at"),)

    id: Mapped[int] = pk()
    post_id: Mapped[int] = fk("posts.id")
    author_id: Mapped[int] = fk("users.id", index=True)
    body: Mapped[str] = mapped_column(String(500))

    author: Mapped[User] = relationship()


class Report(Timestamps, Base):
    __tablename__ = "reports"
    __table_args__ = (UniqueConstraint("post_id", "reporter_id"), Index(None, "status", "created_at"))

    id: Mapped[int] = pk()
    post_id: Mapped[int] = fk("posts.id")
    reporter_id: Mapped[int] = fk("users.id", index=True)
    reason: Mapped[str] = mapped_column(String(80))
    details: Mapped[str] = mapped_column(String(800), default="")
    status: Mapped[ReportStatus] = mapped_column(enum_type(ReportStatus), default=ReportStatus.open)
    handled_by_id: Mapped[int | None] = fk("users.id", "SET NULL")
    handled_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    post: Mapped[Post] = relationship()
    reporter: Mapped[User] = relationship(foreign_keys=[reporter_id])


class Application(Timestamps, Base):
    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint("post_id", "applicant_id"),
        Index(None, "applicant_id", "created_at"),
        Index(None, "status"),
    )

    id: Mapped[int] = pk()
    post_id: Mapped[int] = fk("posts.id")
    applicant_id: Mapped[int] = fk("users.id")
    message: Mapped[str] = mapped_column(String(800), default="")
    cv_file_id: Mapped[int | None] = fk("files.id", "SET NULL", index=True)
    status: Mapped[ApplicationStatus] = mapped_column(
        enum_type(ApplicationStatus), default=ApplicationStatus.pending
    )

    post: Mapped[Post] = relationship()
    applicant: Mapped[User] = relationship()
    cv: Mapped[StoredFile | None] = relationship()
    history: Mapped[list["ApplicationEvent"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True,
        order_by="ApplicationEvent.created_at, ApplicationEvent.id",
    )


class ApplicationEvent(Created, Base):
    __tablename__ = "application_events"

    id: Mapped[int] = pk()
    application_id: Mapped[int] = fk("applications.id", index=True)
    status: Mapped[ApplicationStatus] = mapped_column(enum_type(ApplicationStatus))
    note: Mapped[str] = mapped_column(String(500), default="")
    changed_by_id: Mapped[int | None] = fk("users.id", "SET NULL")
