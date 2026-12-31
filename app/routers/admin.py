"""Supervision. Aucune de ces routes n'est un passage obligé pour les membres."""

from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import exists, func, or_, select

from app.core.dependencies import DB, Admin, require
from app.core.errors import not_found
from app.models import ActivityEvent, Application, CompanyProfile, Post, Report, User
from app.models.enums import (
    AccountStatus,
    ApplicationStatus,
    ModerationStatus,
    PostStatus,
    PostType,
    ReferenceKind,
    ReportStatus,
    Role,
    VerificationStatus,
)
from app.schemas.account import CompanyPrivateOut
from app.schemas.base import Page
from app.schemas.content import (
    ActivityOut,
    AdminStatsOut,
    AdminUserOut,
    ApplicationOut,
    PostOut,
    ReasonIn,
    ReferenceIn,
    ReportOut,
)
from app.services import accounts, admin, applications, posts, stats
from app.services.common import reference_list
from app.utils.pagination import Paging, paginate
from app.utils.text import like

router = APIRouter(
    prefix="/admin", tags=["Administration"],
    dependencies=[Depends(require(Role.admin, message="Action réservée à l'administrateur."))],
)


def _users_out(db, rows: list[User]) -> list[dict]:
    ids = [u.id for u in rows]
    published = dict(db.execute(select(Post.author_id, func.count()).where(Post.author_id.in_(ids))
                                .group_by(Post.author_id)).all())
    applied = dict(db.execute(select(Application.applicant_id, func.count())
                              .where(Application.applicant_id.in_(ids))
                              .group_by(Application.applicant_id)).all())
    return [{
        "id": u.id, "role": u.role, "name": u.display_name, "first_name": u.first_name,
        "last_name": u.last_name, "email": u.email, "phone": u.phone, "city": u.city,
        "headline": u.profile.headline if u.profile else "", "status": u.status,
        "suspension_reason": u.suspension_reason, "company_id": u.company.id if u.company else None,
        "posts_count": published.get(u.id, 0), "applications_count": applied.get(u.id, 0),
        "last_login_at": u.last_login_at, "created_at": u.created_at,
    } for u in rows]


@router.get("/users", response_model=Page[AdminUserOut], summary="Comptes")
def users(db: DB, q: str | None = None, role: Role | None = None, status: AccountStatus | None = None,
          paging: Paging = Depends()):
    query = select(User)
    if q:
        pattern = like(q.strip())
        query = query.where(or_(func.concat(User.first_name, " ", User.last_name).like(pattern),
                                User.email.like(pattern)))
    if role:
        query = query.where(User.role == role)
    if status:
        query = query.where(User.status == status)
    query = query.order_by(User.created_at.desc(), User.id.desc())
    return paginate(db, query, paging, lambda rows: _users_out(db, rows))


@router.get("/users/{user_id}", response_model=AdminUserOut, summary="Un compte")
def user_detail(user_id: int, db: DB):
    user = db.get(User, user_id)
    if user is None:
        raise not_found("Compte introuvable.")
    return _users_out(db, [user])[0]


@router.post("/users/{user_id}/suspend", response_model=AdminUserOut,
             summary="Suspendre un compte (motif obligatoire)")
def suspend(user_id: int, data: ReasonIn, me: Admin, db: DB):
    return _users_out(db, [admin.suspend(db, me, user_id, data.reason)])[0]


@router.post("/users/{user_id}/reactivate", response_model=AdminUserOut, summary="Réactiver")
def reactivate(user_id: int, me: Admin, db: DB):
    return _users_out(db, [admin.reactivate(db, me, user_id)])[0]


@router.delete("/users/{user_id}", status_code=204, summary="Supprimer définitivement un compte")
def delete_user(user_id: int, me: Admin, db: DB):
    admin.delete_user(db, me, user_id)
    return Response(status_code=204)


@router.get("/companies", response_model=Page[CompanyPrivateOut], summary="Entreprises")
def companies(db: DB, q: str | None = None, verification: VerificationStatus | None = None,
              paging: Paging = Depends()):
    query = select(CompanyProfile)
    if q:
        pattern = like(q.strip())
        query = query.where(or_(CompanyProfile.name.like(pattern), CompanyProfile.legal_name.like(pattern),
                                CompanyProfile.email.like(pattern), CompanyProfile.rccm.like(pattern)))
    if verification:
        query = query.where(CompanyProfile.verification_status == verification)
    query = query.order_by(CompanyProfile.created_at.desc(), CompanyProfile.id.desc())
    return paginate(db, query, paging, lambda rows: [accounts.company_private(db, c) for c in rows])


@router.get("/companies/{company_id}", response_model=CompanyPrivateOut, summary="Dossier d'une entreprise")
def company_detail(company_id: int, db: DB):
    return accounts.company_private(db, admin.company(db, company_id))


@router.post("/companies/{company_id}/verify", response_model=CompanyPrivateOut, summary="Accorder le badge")
def verify(company_id: int, me: Admin, db: DB):
    return accounts.company_private(db, admin.decide_verification(db, me, company_id, None))


@router.post("/companies/{company_id}/reject", response_model=CompanyPrivateOut,
             summary="Refuser la vérification (le compte reste actif)")
def reject(company_id: int, data: ReasonIn, me: Admin, db: DB):
    return accounts.company_private(db, admin.decide_verification(db, me, company_id, data.reason))


@router.get("/posts", response_model=Page[PostOut], summary="Toutes les publications")
def all_posts(me: Admin, db: DB, q: str | None = None, type: PostType | None = None,
              kind: Literal["companyOffer", "personalOffer", "request"] | None = None,
              status: PostStatus | None = None, moderation: ModerationStatus | None = None,
              reported: bool = False, authorId: int | None = None, paging: Paging = Depends()):
    query = posts.search(posts.base_query(), q=q, type=type, kind=kind, author_id=authorId)
    if status:
        query = query.where(Post.status == status)
    if moderation:
        query = query.where(Post.moderation_status == moderation)
    if reported:
        query = query.where(exists().where(Report.post_id == Post.id, Report.status == ReportStatus.open))
    return paginate(db, query, paging, lambda rows: posts.serialize(db, rows, me))


@router.post("/posts/{post_id}/hide", response_model=PostOut, summary="Masquer (motif obligatoire)")
def hide(post_id: int, data: ReasonIn, me: Admin, db: DB):
    return posts.serialize(db, [admin.hide_post(db, me, post_id, data.reason)], me)[0]


@router.post("/posts/{post_id}/restore", response_model=PostOut, summary="Rétablir")
def restore(post_id: int, me: Admin, db: DB):
    return posts.serialize(db, [admin.restore_post(db, me, post_id)], me)[0]


@router.post("/posts/{post_id}/dismiss-reports", status_code=204, summary="Classer les signalements")
def dismiss(post_id: int, me: Admin, db: DB):
    admin.dismiss_reports(db, me, post_id)
    return Response(status_code=204)


@router.delete("/posts/{post_id}", status_code=204, summary="Supprimer une publication")
def delete_post(post_id: int, me: Admin, db: DB):
    admin.delete_post(db, me, post_id)
    return Response(status_code=204)


@router.get("/reports", response_model=Page[ReportOut], summary="Signalements")
def reports(db: DB, status: ReportStatus | None = ReportStatus.open, postId: int | None = None,
            paging: Paging = Depends()):
    query = select(Report)
    if postId is not None:
        query = query.where(Report.post_id == postId)
    if status:
        query = query.where(Report.status == status)
    query = query.order_by(Report.created_at.desc(), Report.id.desc())
    return paginate(db, query, paging, lambda rows: [{
        "id": r.id, "post_id": r.post_id, "post_title": r.post.title,
        "post_status": "hidden" if r.post.moderation_status == ModerationStatus.hidden else r.post.status.value,
        "reporter_id": r.reporter_id, "reporter_name": r.reporter.display_name, "reason": r.reason,
        "details": r.details, "status": r.status, "created_at": r.created_at,
    } for r in rows])


@router.get("/applications", response_model=Page[ApplicationOut], summary="Candidatures (lecture seule)")
def all_applications(db: DB, status: ApplicationStatus | None = None, applicantId: int | None = None,
                     postId: int | None = None, paging: Paging = Depends()):
    query = select(Application)
    if applicantId is not None:
        query = query.where(Application.applicant_id == applicantId)
    if postId is not None:
        query = query.where(Application.post_id == postId)
    if status:
        query = query.where(Application.status == status)
    query = query.order_by(Application.created_at.desc(), Application.id.desc())
    return paginate(db, query, paging, lambda rows: [applications.serialize(a) for a in rows])


@router.get("/stats", response_model=AdminStatsOut, summary="Indicateurs et graphiques")
def admin_stats(db: DB, period: str = Query("30", pattern="^(7|30|90|all)$")):
    return stats.admin(db, period)


@router.get("/activity", response_model=Page[ActivityOut], summary="Journal d'activité")
def activity(db: DB, category: str | None = None, userId: int | None = None, adminOnly: bool = False,
             paging: Paging = Depends()):
    query = select(ActivityEvent)
    if category:
        query = query.where(ActivityEvent.category == category)
    if userId is not None:
        query = query.where(ActivityEvent.user_id == userId)
    if adminOnly:
        query = query.where(exists().where(User.id == ActivityEvent.actor_id, User.role == Role.admin))
    query = query.order_by(ActivityEvent.created_at.desc(), ActivityEvent.id.desc())
    return paginate(db, query, paging, lambda rows: [{
        "id": e.id, "at": e.created_at, "category": e.category, "type": e.type, "user_id": e.user_id,
        "actor_id": e.actor_id, "description": e.description,
    } for e in rows])


@router.put("/reference/{kind}", summary="Modifier la liste des secteurs, villes ou contrats")
def save_reference(kind: ReferenceKind, data: ReferenceIn, me: Admin, db: DB) -> dict[str, list[str]]:
    admin.save_reference(db, me, kind, data.values)
    return {"values": reference_list(db, kind)}
