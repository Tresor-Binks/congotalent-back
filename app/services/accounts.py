"""Sorties « profil » et règles de confidentialité."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Application, CompanyProfile, NotificationPreference, Post, StoredFile, User
from app.models.enums import (
    AccountStatus,
    FileKind,
    ModerationStatus,
    NotificationType,
    PostStatus,
)
from app.services.files import file_out, file_url


def is_recruiter_of(db: Session, viewer: User | None, candidate_id: int) -> bool:
    """Vrai si `candidate_id` a postulé à une publication de `viewer`."""
    if viewer is None:
        return False
    return bool(db.scalar(
        select(func.count()).select_from(Application).join(Post, Post.id == Application.post_id)
        .where(Application.applicant_id == candidate_id, Post.author_id == viewer.id)
    ))


def preferences(db: Session, user_id: int) -> dict:
    stored = dict(db.execute(
        select(NotificationPreference.type, NotificationPreference.enabled)
        .where(NotificationPreference.user_id == user_id)).all())
    return {t: stored.get(t, True) for t in NotificationType}


def _entries(user: User, kind: str) -> list[dict]:
    return [
        {"title": e.title, "place": e.place, "period": e.period, "details": e.details}
        for e in user.entries if e.kind == kind
    ]


def company_public(db: Session, company: CompanyProfile) -> dict:
    active = db.scalar(select(func.count()).where(
        Post.company_id == company.id, Post.status == PostStatus.active,
        Post.moderation_status == ModerationStatus.visible))
    fields = (
        "id", "name", "legal_name", "email", "phone", "sector", "city", "address", "legal_form",
        "description", "presentation", "missions", "size", "website", "socials", "created_at",
    )
    is_active = company.user.status == AccountStatus.active
    return {
        **{f: getattr(company, f) for f in fields},
        "owner_id": company.user_id,
        "logo_url": file_url(company.logo),
        "cover_url": file_url(company.cover),
        "verification": company.verification_status,
        "is_active": is_active,
        "active_offers": active if is_active else 0,
    }


def company_private(db: Session, company: CompanyProfile) -> dict:
    documents = db.scalars(select(StoredFile).where(
        StoredFile.owner_id == company.user_id, StoredFile.kind == FileKind.verification,
        StoredFile.deleted_at.is_(None)).order_by(StoredFile.id))
    return {
        **company_public(db, company),
        "rccm": company.rccm, "niu": company.niu, "representative": company.representative,
        "representative_role": company.representative_role,
        "rejection_reason": company.rejection_reason,
        "suspension_reason": company.user.suspension_reason,
        "documents": [file_out(d) for d in documents],
    }


def me_out(db: Session, user: User) -> dict:
    out = {
        "id": user.id, "role": user.role, "first_name": user.first_name, "last_name": user.last_name,
        "email": user.email, "phone": user.phone, "city": user.city, "status": user.status,
        "created_at": user.created_at, "notification_prefs": preferences(db, user.id),
    }
    if p := user.profile:
        cv = p.cv if p.cv and not p.cv.deleted_at else None
        out |= {
            "gender": p.gender, "headline": p.headline, "bio": p.bio, "skills": p.skills, "certifications": p.certifications,
            "experiences": _entries(user, "experience"), "educations": _entries(user, "education"),
            "photo_url": file_url(p.photo), "cv": file_out(cv), "phone_public": p.phone_public,
            "email_public": p.email_public, "profile_searchable": p.profile_searchable,
            "verified": p.verified_badge,
        }
    if user.company:
        out["company"] = company_private(db, user.company)
    return out


def public_user(db: Session, user: User, viewer: User | None) -> dict:
    p = user.profile
    trusted = viewer is not None and (
        viewer.id == user.id or viewer.is_admin or is_recruiter_of(db, viewer, user.id))
    visible = p.profile_searchable or trusted
    return {
        "id": user.id, "role": user.role, "first_name": user.first_name, "last_name": user.last_name,
        "city": user.city, "gender": p.gender, "headline": p.headline, "photo_url": file_url(p.photo),
        "verified": p.verified_badge, "created_at": user.created_at, "career_visible": visible,
        "bio": p.bio if visible else "",
        "skills": p.skills if visible else [],
        "certifications": p.certifications if visible else [],
        "experiences": _entries(user, "experience") if visible else [],
        "educations": _entries(user, "education") if visible else [],
        "phone": user.phone if p.phone_public or trusted else None,
        "email": user.email if p.email_public or trusted else None,
    }
