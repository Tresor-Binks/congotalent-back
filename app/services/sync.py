"""Instantané pour l'application mobile : la forme JSON des modèles Dart (`Database`).

Chaque rôle ne reçoit que ce qu'il a le droit de voir. Les listes sont plafonnées aux éléments
les plus récents ; les routes paginées restent disponibles au-delà.
"""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import (
    ActivityEvent, Application, Comment, CompanyProfile, Favorite, Notification, Post, PostLike,
    Report, StoredFile, User,
)
from app.models.enums import (
    AccountStatus, FileKind, ModerationStatus, ReferenceKind, ReportStatus, Role,
)
from app.services import accounts, posts
from app.services.common import reference_list
from app.services.files import file_url

MAX_POSTS, MAX_COMMENTS, MAX_APPLICATIONS = 500, 3000, 2000
MAX_NOTIFICATIONS, MAX_ACTIVITY = 200, 500


def _cv(file: StoredFile | None) -> dict | None:
    return None if file is None else {"name": file.original_name, "size": file.size_bytes, "path": file_url(file)}


def _newest(model):
    return (model.created_at.desc(), model.id.desc())


def _visible_posts(db: Session, viewer: User | None) -> list[Post]:
    query = posts.base_query()
    if viewer is None:
        return list(db.scalars(query.where(posts.public_clause()).order_by(*_newest(Post)).limit(MAX_POSTS)))
    if viewer.is_admin:
        # Les brouillons restent privés.
        query = query.where(Post.status != "draft")
        return list(db.scalars(query.order_by(*_newest(Post)).limit(MAX_POSTS * 4)))
    found = {p.id: p for p in db.scalars(
        query.where(posts.public_clause()).order_by(*_newest(Post)).limit(MAX_POSTS))}
    # Toujours présentes : les siennes, ses favoris et les offres liées à ses candidatures.
    applied = select(Application.post_id).where(Application.applicant_id == viewer.id)
    favorite = select(Favorite.post_id).where(Favorite.user_id == viewer.id)
    for p in db.scalars(posts.base_query().where(or_(
        Post.author_id == viewer.id,
        Post.id.in_(applied),
        (Post.id.in_(favorite)) & posts.visible_to_others_clause(),
    ))):
        found[p.id] = p
    return list(found.values())


def _user_json(user: User, viewer: User | None, recruiter_of: set[int]) -> dict:
    """Forme `AppUser`. Les champs non autorisés restent vides."""
    me = viewer is not None and viewer.id == user.id
    trusted = me or (viewer is not None and (viewer.is_admin or user.id in recruiter_of))
    p = user.profile
    career = trusted or bool(p and p.profile_searchable)
    entries = lambda kind: [  # noqa: E731
        {"title": e.title, "place": e.place, "period": e.period, "details": e.details}
        for e in user.entries if e.kind == kind] if career else []
    cv = p.cv if p and p.cv and not p.cv.deleted_at and trusted else None
    admin = viewer is not None and viewer.is_admin
    company = user.company
    return {
        "id": str(user.id),
        # Le nom du représentant n'est pas public.
        "firstName": user.first_name if company is None or me or admin else company.name,
        "lastName": user.last_name,
        "email": user.email if trusted or (p and p.email_public) else "",
        "phone": user.phone if trusted or (p and p.phone_public) else "",
        "city": user.city,
        "gender": p.gender if p else None,
        "passwordDigest": "",
        "createdAt": user.created_at,
        "headline": p.headline if p else "",
        "bio": p.bio if p and career else "",
        "skills": p.skills if p and career else [],
        "experiences": entries("experience"),
        "educations": entries("education"),
        "certifications": p.certifications if p and career else [],
        "photo": file_url(p.photo) if p else None,
        "cv": _cv(cv),
        "phonePublic": bool(p and p.phone_public),
        "emailPublic": bool(p and p.email_public),
        "profileSearchable": bool(p is None or p.profile_searchable),
        "verified": bool(p and p.verified_badge),
        "role": user.role.value,
        "blocked": user.status == AccountStatus.suspended,
        "notificationPrefs": {},
    }


def _company_json(db: Session, company: CompanyProfile, viewer: User | None) -> dict:
    private = viewer is not None and (viewer.is_admin or viewer.id == company.user_id)
    documents = []
    if private:
        documents = [_cv(f) for f in db.scalars(select(StoredFile).where(
            StoredFile.owner_id == company.user_id, StoredFile.kind == FileKind.verification,
            StoredFile.deleted_at.is_(None)).order_by(StoredFile.id))]
    public = {
        f: getattr(company, f) for f in
        ("name", "email", "phone", "sector", "city", "address", "description", "presentation",
         "missions", "size", "website", "socials")
    }
    return {
        **public,
        "id": str(company.id),
        "ownerId": str(company.user_id),
        "legalName": company.legal_name,
        "legalForm": company.legal_form,
        "rccm": company.rccm if private else "",
        "niu": company.niu if private else "",
        "representative": company.representative if private else "",
        "representativeRole": company.representative_role if private else "",
        "logo": file_url(company.logo),
        "cover": file_url(company.cover),
        "verification": company.verification_status.value,
        "rejectionReason": company.rejection_reason if private else "",
        "isActive": company.user.status == AccountStatus.active,
        "documents": documents,
        "createdAt": company.created_at,
    }


def _post_json(p: Post, viewer: User | None, reports: list[Report]) -> dict:
    private = viewer is not None and (viewer.id == p.author_id or viewer.is_admin)
    fields = ("title", "description", "sector", "city", "location", "contract", "experience", "views",
              "positions", "qualifications", "responsibilities", "benefits", "contact", "background",
              "education", "mobility", "availability")
    return {
        **{f: getattr(p, f) for f in fields},
        "id": str(p.id),
        "type": p.type.value,
        "authorId": str(p.author_id),
        "companyId": str(p.company_id) if p.company_id else None,
        "employerName": (p.company.name if p.company else p.author.full_name) if p.is_offer else "",
        "salaryMin": p.salary_min,
        "salaryMax": p.salary_max,
        "status": "hidden" if p.moderation_status == ModerationStatus.hidden else p.status.value,
        "skills": p.skills,
        "reports": [{"userId": str(r.reporter_id), "reason": r.reason, "details": r.details,
                     "at": r.created_at} for r in reports],
        "studyLevel": p.study_level,
        "moderationReason": p.moderation_reason if private else "",
        "deadline": p.deadline.isoformat() if p.deadline else None,
        "cv": _cv(p.cv) if viewer else None,
        "createdAt": p.created_at,
    }


def snapshot(db: Session, viewer: User | None) -> dict:
    visible = _visible_posts(db, viewer)
    post_ids = [p.id for p in visible]

    comments = list(db.scalars(select(Comment).where(Comment.post_id.in_(post_ids))
                               .order_by(*_newest(Comment)).limit(MAX_COMMENTS)))

    applications: list[Application] = []
    if viewer:
        query = select(Application).join(Post, Post.id == Application.post_id).options(
            selectinload(Application.history))
        if not viewer.is_admin:
            query = query.where(or_(Application.applicant_id == viewer.id, Post.author_id == viewer.id))
        applications = list(db.scalars(query.order_by(*_newest(Application)).limit(MAX_APPLICATIONS)))
    recruiter_of = {a.applicant_id for a in applications if a.post.author_id == viewer.id} if viewer else set()

    reports: dict[int, list[Report]] = {}
    if viewer:
        query = select(Report).where(Report.status == ReportStatus.open, Report.post_id.in_(post_ids))
        if not viewer.is_admin:  # chacun ne connaît que ses propres signalements
            query = query.where(Report.reporter_id == viewer.id)
        for r in db.scalars(query):
            reports.setdefault(r.post_id, []).append(r)

    notifications = []
    if viewer:
        notifications = list(db.scalars(select(Notification).where(Notification.user_id == viewer.id)
                                        .order_by(*_newest(Notification)).limit(MAX_NOTIFICATIONS)))
    activity = []
    if viewer and viewer.is_admin:
        activity = list(db.scalars(select(ActivityEvent).order_by(*_newest(ActivityEvent)).limit(MAX_ACTIVITY)))

    # « J'aime » : le total est public, l'identité des autres ne l'est pas.
    likes: list[str] = []
    mine: set[int] = set()
    if viewer:
        mine = set(db.scalars(select(PostLike.post_id).where(PostLike.user_id == viewer.id)))
    for post_id, count in db.execute(select(PostLike.post_id, func.count())
                                     .where(PostLike.post_id.in_(post_ids)).group_by(PostLike.post_id)):
        if post_id in mine:
            likes.append(f"{viewer.id}|{post_id}")
            count -= 1
        likes += [f"anon{i}|{post_id}" for i in range(count)]

    if viewer and viewer.is_admin:
        users = list(db.scalars(select(User)))
    else:
        ids = {p.author_id for p in visible} | {c.author_id for c in comments}
        ids |= {a.applicant_id for a in applications} | {n.actor_id for n in notifications if n.actor_id}
        if viewer:
            ids.add(viewer.id)
        users = list(db.scalars(select(User).where(User.id.in_(ids), or_(User.role != Role.admin,
                     User.id == (viewer.id if viewer else 0)))))
    user_json = [_user_json(u, viewer, recruiter_of) for u in users]
    if viewer:
        for item in user_json:
            if item["id"] == str(viewer.id):
                item["notificationPrefs"] = {t.value: on for t, on in accounts.preferences(db, viewer.id).items()}

    if viewer and viewer.is_admin:
        companies = list(db.scalars(select(CompanyProfile)))
    else:
        companies = [u.company for u in users if u.company]

    return {
        "me": str(viewer.id) if viewer else None,
        "users": user_json,
        "companies": [_company_json(db, c, viewer) for c in companies],
        "posts": [_post_json(p, viewer, reports.get(p.id, [])) for p in visible],
        "comments": [{"id": str(c.id), "postId": str(c.post_id), "authorId": str(c.author_id),
                      "text": c.body, "createdAt": c.created_at} for c in comments],
        "applications": [{
            "id": str(a.id), "postId": str(a.post_id), "applicantId": str(a.applicant_id),
            "message": a.message, "cv": _cv(a.cv),
            "history": [{"status": e.status.value, "at": e.created_at, "note": e.note} for e in a.history],
        } for a in applications],
        "notifications": [{
            "id": str(n.id), "userId": str(n.user_id), "role": viewer.role.value, "type": n.type.value,
            "title": n.title, "body": n.body, "createdAt": n.created_at, "route": n.route,
            "actorId": str(n.actor_id) if n.actor_id else None,
            "postId": str(n.post_id) if n.post_id else None,
            "status": n.application_status.value if n.application_status else None,
            "read": n.read_at is not None,
        } for n in notifications],
        "likes": likes,
        "favorites": [f"{viewer.id}|{i}" for i in db.scalars(
            select(Favorite.post_id).where(Favorite.user_id == viewer.id))] if viewer else [],
        "activity": [{"id": str(e.id), "at": e.created_at, "type": e.type,
                      "userId": str(e.user_id or e.actor_id or 0), "description": e.description,
                      "category": e.category} for e in activity],
        "sectors": reference_list(db, ReferenceKind.sector),
        "cities": reference_list(db, ReferenceKind.city),
        "contracts": reference_list(db, ReferenceKind.contract),
    }
