"""Indicateurs des tableaux de bord (mêmes calculs que lib/core/utils/stats.dart)."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.base import LOCAL_ZONE, utcnow
from app.models import ActivityEvent, Application, CompanyProfile, Post, Report, User
from app.models.enums import (
    AccountStatus,
    ApplicationStatus,
    ModerationStatus,
    PostStatus,
    PostType,
    ReportStatus,
    Role,
    VerificationStatus,
)

PERIODS = {"7": 7, "30": 30, "90": 90, "all": None}
BUCKETS = 7


def series(dates: list[datetime], days: int | None, now: datetime | None = None) -> list[dict]:
    """Répartit des dates en 7 tranches égales couvrant la période."""
    end = now or utcnow()
    span = days if days is not None else (end - min([end, *dates])).days + 1
    span = max(span, BUCKETS)
    width = span * 24 / BUCKETS
    counts = [0] * BUCKETS
    for d in dates:
        hours = (end - d).total_seconds() / 3600
        if 0 <= hours < span * 24:
            counts[BUCKETS - 1 - min(int(hours // width), BUCKETS - 1)] += 1
    labels = [(end - timedelta(hours=round(width * (BUCKETS - 1 - i)))).astimezone(LOCAL_ZONE) for i in range(BUCKETS)]
    return [{"label": f"{d.day}/{d.month}", "value": c} for d, c in zip(labels, counts)]


def _ranked(rows, limit: int = 6) -> list[dict]:
    return [{"label": label, "value": value} for label, value in sorted(rows, key=lambda r: -r[1])[:limit]]


def _by(db: Session, column, *where) -> dict:
    return dict(db.execute(select(column, func.count()).where(*where).group_by(column)).all())


def _dates(db: Session, column, *where) -> list[datetime]:
    since = utcnow() - timedelta(days=3650)
    return [d.astimezone(UTC) for d in db.scalars(select(column).where(column >= since, *where))]


def company(db: Session, user: User, period: str) -> dict:
    days = PERIODS[period]
    mine = Post.author_id == user.id
    received = select(Application).join(Post, Post.id == Application.post_id).where(mine)
    offers = _by(db, Post.status, mine)
    hidden = db.scalar(select(func.count()).where(mine, Post.moderation_status == ModerationStatus.hidden))
    statuses = dict(db.execute(
        select(Application.status, func.count()).join(Post, Post.id == Application.post_id)
        .where(mine).group_by(Application.status)).all())
    dates = [a.created_at for a in db.scalars(received)]
    per_offer = db.execute(
        select(Post.title, func.count(Application.id)).join(Application, Application.post_id == Post.id)
        .where(mine).group_by(Post.id, Post.title)).all()
    views = db.execute(select(Post.title, Post.views).where(mine, Post.views > 0)).all()
    return {
        "period": period,
        "offers": {
            "total": sum(offers.values()), "hidden": hidden,
            **{s.value: offers.get(s, 0) for s in PostStatus},
        },
        "applications": {"total": len(dates), **{s.value: statuses.get(s, 0) for s in ApplicationStatus}},
        "applications_over_time": series(dates, days),
        "applications_per_offer": _ranked(per_offer),
        "views_per_offer": _ranked(views),
    }


def admin(db: Session, period: str) -> dict:
    days = PERIODS[period]
    since = utcnow() - timedelta(days=days) if days else datetime(1970, 1, 1, tzinfo=UTC)
    member = User.role != Role.admin
    count = lambda model, *where: db.scalar(select(func.count()).select_from(model).where(*where))  # noqa: E731
    verification = _by(db, CompanyProfile.verification_status)
    applications = _by(db, Application.status)
    offers_sector = db.execute(
        select(Post.sector, func.count()).where(Post.type == PostType.offer, Post.status != PostStatus.draft)
        .group_by(Post.sector)).all()
    cities = db.execute(select(User.city, func.count()).where(member).group_by(User.city)).all()
    published = Post.status != PostStatus.draft
    return {
        "period": period,
        "users": {
            "total": count(User, member),
            "personal": count(User, User.role == Role.personal),
            "company": count(User, User.role == Role.company),
            "new": count(User, member, User.created_at >= since),
            "active": count(User, member, User.last_login_at >= since),
            "suspended": count(User, member, User.status == AccountStatus.suspended),
        },
        "companies": {
            "total": count(CompanyProfile),
            **{s.value: verification.get(s, 0) for s in VerificationStatus},
        },
        "posts": {
            "total": count(Post, published),
            "companyOffers": count(Post, published, Post.type == PostType.offer, Post.company_id.is_not(None)),
            "personalOffers": count(Post, published, Post.type == PostType.offer, Post.company_id.is_(None)),
            "requests": count(Post, published, Post.type == PostType.request),
            "active": count(Post, Post.status == PostStatus.active,
                            Post.moderation_status == ModerationStatus.visible),
            "closed": count(Post, Post.status == PostStatus.closed),
            "hidden": count(Post, Post.moderation_status == ModerationStatus.hidden),
            "reported": db.scalar(select(func.count(func.distinct(Report.post_id)))
                                  .where(Report.status == ReportStatus.open)),
        },
        "applications": {
            "total": sum(applications.values()),
            **{s.value: applications.get(s, 0) for s in ApplicationStatus},
        },
        "signups_over_time": series(_dates(db, User.created_at, member), days),
        "posts_over_time": series(_dates(db, Post.created_at, published), days),
        "applications_over_time": series(_dates(db, Application.created_at), days),
        "activity_over_time": series(_dates(db, ActivityEvent.created_at), days),
        "users_by_city": _ranked(cities),
        "offers_by_sector": _ranked(offers_sector),
    }
