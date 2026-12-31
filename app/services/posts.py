"""Publications : visibilité, recherche, création, modification et interactions."""

from datetime import timedelta

from sqlalchemy import Select, and_, exists, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core import constants
from app.core.errors import conflict, forbidden, invalid, not_found
from app.database.base import local_today, utcnow
from app.models import (
    Application,
    Comment,
    CompanyProfile,
    Favorite,
    Notification,
    Post,
    PostLike,
    PostSkill,
    Report,
    User,
)
from app.models.enums import (
    AccountStatus,
    ModerationStatus,
    NotificationType,
    PostStatus,
    PostType,
    ReferenceKind,
    ReportStatus,
    Role,
)
from app.schemas.content import PostCreateIn, PostFields, PostUpdateIn
from app.services.common import check_reference, log, notify, notify_admins
from app.services.files import file_out, file_url, owned_cv
from app.utils.text import like


def public_clause():
    """Une publication est publique si elle est active, non masquée et son auteur non suspendu.
    La vérification de l'entreprise n'intervient jamais."""
    return and_(
        Post.status == PostStatus.active,
        Post.moderation_status == ModerationStatus.visible,
        exists().where(User.id == Post.author_id, User.status == AccountStatus.active),
    )


def visible_to_others_clause():
    """Publique ou clôturée : ce qu'un autre membre peut encore ouvrir."""
    return and_(
        Post.status != PostStatus.draft,
        Post.moderation_status == ModerationStatus.visible,
        exists().where(User.id == Post.author_id, User.status == AccountStatus.active),
    )


def base_query() -> Select:
    return select(Post).options(selectinload(Post.skill_rows))


def search(
    query: Select, *, q=None, type=None, kind=None, sector=None, city=None, location=None, contract=None,
    experience=None, salary_min=None, salary_max=None, max_age_days=None, company_id=None,
    author_id=None, sort="recent",
) -> Select:
    """Mêmes critères que `PostFilter` (Flutter). La collation MySQL ignore accents et majuscules."""
    for word in (q or "").split()[:8]:
        pattern = like(word)
        query = query.where(or_(
            Post.title.like(pattern), Post.description.like(pattern), Post.sector.like(pattern),
            Post.city.like(pattern),
            exists().where(PostSkill.post_id == Post.id, PostSkill.name.like(pattern)),
            exists().where(User.id == Post.author_id, User.role == Role.personal,
                           func.concat(User.first_name, " ", User.last_name).like(pattern)),
            Post.company.has(CompanyProfile.name.like(pattern)),
        ))
    if type:
        query = query.where(Post.type == type)
    if kind == "companyOffer":
        query = query.where(Post.type == PostType.offer, Post.company_id.is_not(None))
    elif kind == "personalOffer":
        query = query.where(Post.type == PostType.offer, Post.company_id.is_(None))
    elif kind == "request":
        query = query.where(Post.type == PostType.request)
    for column, value in ((Post.sector, sector), (Post.city, city), (Post.contract, contract),
                          (Post.experience, experience), (Post.company_id, company_id),
                          (Post.author_id, author_id)):
        if value is not None:
            query = query.where(column == value)
    if location and location.strip():
        query = query.where(func.concat_ws(" ", Post.location, Post.city, Post.mobility).like(like(location.strip())))
    if salary_min is not None or salary_max is not None:
        # La fourchette de l'annonce doit croiser la fourchette demandée.
        low = func.coalesce(Post.salary_min, Post.salary_max)
        high = func.coalesce(Post.salary_max, Post.salary_min)
        query = query.where(low.is_not(None))
        if salary_min is not None:
            query = query.where(high >= salary_min)
        if salary_max is not None:
            query = query.where(low <= salary_max)
    if max_age_days is not None:
        query = query.where(Post.created_at >= utcnow() - timedelta(days=max_age_days))
    if sort == "popular":
        likes = select(func.count()).where(PostLike.post_id == Post.id).scalar_subquery()
        return query.order_by((Post.views + likes * 10).desc(), Post.id.desc())
    return query.order_by(Post.created_at.desc(), Post.id.desc())


def get(db: Session, post_id: int) -> Post:
    post = db.get(Post, post_id)
    if post is None:
        raise not_found("Cette publication n'est plus disponible.")
    return post


def can_view(db: Session, post: Post, viewer: User | None) -> bool:
    """Une annonce clôturée reste consultable (favoris, candidatures) ; un brouillon ou une
    annonce masquée ne l'est que par son auteur et l'administrateur."""
    if viewer is not None and (viewer.id == post.author_id or viewer.is_admin):
        return True
    return (post.moderation_status == ModerationStatus.visible and post.status != PostStatus.draft
            and post.author.status == AccountStatus.active)


def get_visible(db: Session, post_id: int, viewer: User | None) -> Post:
    post = get(db, post_id)
    if not can_view(db, post, viewer):
        raise not_found("Cette publication n'est plus disponible.")
    return post


def get_own(db: Session, post_id: int, user: User) -> Post:
    post = get(db, post_id)
    if post.author_id != user.id:
        if not can_view(db, post, user):
            raise not_found("Cette publication n'est plus disponible.")
        raise forbidden("Seul l'auteur peut modifier cette publication.", "not_owner")
    return post


def _validate(db: Session, data: PostFields, post_type: PostType, *, draft: bool, previous: Post | None):
    for field, kind in (("sector", ReferenceKind.sector), ("city", ReferenceKind.city),
                        ("contract", ReferenceKind.contract)):
        value = getattr(data, field)
        if previous is None or getattr(previous, field) != value:
            check_reference(db, kind, value, field)
    for field, allowed, alias in (
        ("experience", constants.EXPERIENCE_LEVELS, "experience"),
        ("availability", ["", *constants.AVAILABILITIES], "availability"),
        ("study_level", ["", *constants.STUDY_LEVELS], "studyLevel"),
    ):
        if getattr(data, field) not in allowed:
            raise invalid(alias, "Valeur non proposée.")
    if data.salary_min and data.salary_max and data.salary_min > data.salary_max:
        raise invalid("salaryMax", "Le salaire minimum dépasse le salaire maximum.")
    if data.deadline and (previous is None or previous.deadline != data.deadline):
        if data.deadline < local_today():
            raise invalid("deadline", "La date limite est passée.")
        if data.deadline > local_today() + timedelta(days=366):
            raise invalid("deadline", "Un an au maximum.")
    if draft:
        return
    required = ["description"]
    required += ["qualifications", "responsibilities"] if post_type == PostType.offer else ["skills"]
    for field in required:
        if not getattr(data, field):
            raise invalid(field, "Ce champ est obligatoire.")


def _apply_fields(db: Session, post: Post, data: PostFields, user: User) -> None:
    values = data.model_dump(exclude={"skills", "cv_file_id", "type", "draft", "publish"})
    if post.type == PostType.request:
        values |= {"salary_max": None, "deadline": None, "positions": 1, "study_level": ""}
        if data.cv_file_id != post.cv_file_id:
            post.cv = owned_cv(db, user, data.cv_file_id) if data.cv_file_id else None
    elif data.cv_file_id is not None:
        raise invalid("cvFileId", "Un CV ne se joint qu'à une demande d'emploi.")
    for key, value in values.items():
        setattr(post, key, value)
    if post.skills != data.skills:
        post.skill_rows.clear()
        db.flush()
        post.skill_rows.extend(PostSkill(position=i, name=s) for i, s in enumerate(data.skills))


def _announce(db: Session, post: Post) -> None:
    """Prévient les particuliers de la même ville qu'une offre d'entreprise est en ligne."""
    if post.type != PostType.offer or post.company is None:
        return
    for user_id in db.scalars(select(User.id).where(
            User.role == Role.personal, User.status == AccountStatus.active, User.city == post.city,
            User.id != post.author_id)):
        notify(db, user_id, NotificationType.offer, f"Nouvelle offre à {post.city}",
               f"{post.company.name} recrute : {post.title}.", route=f"/post/{post.id}",
               actor_id=post.author_id, post_id=post.id)


def _publish(db: Session, post: Post) -> None:
    if post.published_at is None:
        post.published_at = utcnow()
        if post.moderation_status == ModerationStatus.visible:
            _announce(db, post)


def create(db: Session, user: User, data: PostCreateIn) -> Post:
    """Mise en ligne immédiate, sans validation préalable."""
    if user.role == Role.company and data.type != PostType.offer:
        raise forbidden("Une entreprise ne peut publier que des offres d’emploi.", "role_forbidden")
    _validate(db, data, data.type, draft=data.draft, previous=None)
    post = Post(
        type=data.type, author=user, company=user.company, skill_rows=[], cv=None,
        status=PostStatus.draft if data.draft else PostStatus.active,
    )
    _apply_fields(db, post, data, user)
    db.add(post)
    db.flush()
    if not data.draft:
        _publish(db, post)
    label = "Offre" if post.is_offer else "Demande"
    log(db, "Publication", "Publication", user.id,
        f"{label} « {post.title} » ({'brouillon' if data.draft else 'en ligne'}).")
    db.commit()
    return post


def update(db: Session, user: User, post_id: int, data: PostUpdateIn) -> Post:
    post = get_own(db, post_id, user)
    draft = post.status == PostStatus.draft and not data.publish
    _validate(db, data, post.type, draft=draft, previous=post)
    _apply_fields(db, post, data, user)
    post.updated_at = utcnow()
    if post.status == PostStatus.draft and data.publish:
        post.status = PostStatus.active
        db.flush()
        _publish(db, post)
    log(db, "Publication", "Modification", user.id, f"« {post.title} » modifiée.")
    db.commit()
    return post


def set_status(db: Session, user: User, post_id: int, status: str) -> Post:
    post = get_own(db, post_id, user)
    if post.status == PostStatus.draft:
        raise conflict("Publiez d'abord ce brouillon.", "invalid_transition")
    post.status = PostStatus(status)
    log(db, "Publication", "Modification", user.id,
        f"« {post.title} » : {'en ligne' if status == 'active' else 'clôturée'}.")
    db.commit()
    return post


def delete(db: Session, user: User, post_id: int) -> None:
    post = get_own(db, post_id, user)
    log(db, "Publication", "Suppression", user.id, f"Annonce « {post.title} » supprimée.")
    db.delete(post)  # candidatures, commentaires, favoris et alertes suivent (ON DELETE CASCADE)
    db.commit()


def add_view(db: Session, post: Post, viewer: User | None) -> None:
    if viewer is None or viewer.id != post.author_id:
        # Incrément fait par MySQL pour ne pas perdre de vues simultanées.
        db.execute(Post.__table__.update().where(Post.id == post.id)
                   .values(views=Post.views + 1, updated_at=Post.updated_at))
        db.commit()


def like_post(db: Session, user: User, post_id: int, liked: bool) -> None:
    post = get_visible(db, post_id, user)
    row = db.get(PostLike, (user.id, post.id))
    if liked and row is None:
        db.add(PostLike(user_id=user.id, post_id=post.id))
        already = db.scalar(select(func.count()).where(
            Notification.user_id == post.author_id, Notification.post_id == post.id,
            Notification.type == NotificationType.interaction, Notification.actor_id == user.id))
        if user.id != post.author_id and not already:
            notify(db, post.author_id, NotificationType.interaction, "Nouvelle interaction",
                   f"{user.display_name} a aimé « {post.title} ».", route=f"/post/{post.id}",
                   actor_id=user.id, post_id=post.id)
    elif not liked and row is not None:
        db.delete(row)
    db.commit()


def set_favorite(db: Session, user: User, post_id: int, favorite: bool) -> None:
    row = db.get(Favorite, (user.id, post_id))
    if favorite and row is None:
        get_visible(db, post_id, user)
        db.add(Favorite(user_id=user.id, post_id=post_id))
    elif not favorite and row is not None:
        db.delete(row)
    db.commit()


def report(db: Session, user: User, post_id: int, reason: str, details: str) -> None:
    """Le signalement n'a aucun effet automatique sur la publication."""
    post = get_visible(db, post_id, user)
    if user.id == post.author_id:
        raise forbidden("Vous ne pouvez pas signaler votre propre publication.")
    if reason not in constants.REPORT_REASONS:
        raise invalid("reason", "Motif non proposé.")
    row = db.scalar(select(Report).where(Report.post_id == post.id, Report.reporter_id == user.id))
    if row is not None and row.status == ReportStatus.open:
        raise conflict("Vous avez déjà signalé cette publication.", "already_reported")
    if row is None:
        row = Report(post_id=post.id, reporter_id=user.id)
        db.add(row)
    row.reason, row.details, row.status = reason, details, ReportStatus.open
    row.handled_at = row.handled_by_id = None
    row.created_at = utcnow()
    notify_admins(db, "Nouveau signalement", f"{reason} : « {post.title} ».",
                  route=f"/post/{post.id}", actor_id=user.id, post_id=post.id)
    log(db, "Modération", "Signalement", user.id, f"{reason} signalé sur « {post.title} ».")
    db.commit()


def add_comment(db: Session, user: User, post_id: int, text: str) -> Comment:
    post = get_visible(db, post_id, user)
    comment = Comment(post_id=post.id, author=user, body=text)
    db.add(comment)
    if user.id != post.author_id:
        notify(db, post.author_id, NotificationType.comment, "Nouveau commentaire",
               f"{user.display_name} : « {text} »", route=f"/post/{post.id}",
               actor_id=user.id, post_id=post.id)
    db.commit()
    return comment


def comment_out(comment: Comment) -> dict:
    author = comment.author
    photo = author.profile.photo if author.profile else (author.company.logo if author.company else None)
    return {
        "id": comment.id, "post_id": comment.post_id, "author_id": author.id,
        "author_name": author.display_name, "author_photo_url": file_url(photo),
        "text": comment.body, "created_at": comment.created_at,
    }


def _counts(db: Session, model, ids: list[int]) -> dict[int, int]:
    return dict(db.execute(
        select(model.post_id, func.count()).where(model.post_id.in_(ids)).group_by(model.post_id)).all())


def _mine(db: Session, model, column, user_id: int, ids: list[int]) -> set[int]:
    return set(db.scalars(select(model.post_id).where(column == user_id, model.post_id.in_(ids))))


def serialize(db: Session, posts: list[Post], viewer: User | None) -> list[dict]:
    """Compteurs et drapeaux chargés par lot pour toute la page."""
    if not posts:
        return []
    ids = [p.id for p in posts]
    likes, comments = _counts(db, PostLike, ids), _counts(db, Comment, ids)
    applications = _counts(db, Application, ids)
    liked = favorite = applied = set()
    if viewer:
        liked = _mine(db, PostLike, PostLike.user_id, viewer.id, ids)
        favorite = _mine(db, Favorite, Favorite.user_id, viewer.id, ids)
        applied = _mine(db, Application, Application.applicant_id, viewer.id, ids)

    out = []
    for p in posts:
        author, company = p.author, p.company
        private = viewer is not None and (viewer.id == p.author_id or viewer.is_admin)
        profile = author.profile
        photo = profile.photo if profile else (company.logo if company else None)
        phone = author.phone if company is None and (private or (profile and profile.phone_public)) else None
        hidden = p.moderation_status == ModerationStatus.hidden
        data = {
            f: getattr(p, f) for f in (
                "id", "type", "author_id", "company_id", "title", "description", "sector", "city",
                "location", "contract", "experience", "salary_min", "salary_max", "skills",
                "qualifications", "responsibilities", "benefits", "contact", "deadline", "positions",
                "study_level", "background", "education", "mobility", "availability", "views",
                "moderation_status", "created_at", "updated_at")
        }
        name = company.name if company else author.full_name
        data |= {
            "kind": "request" if not p.is_offer else ("companyOffer" if company else "personalOffer"),
            "employer_name": name if p.is_offer else "",
            "author_name": name,
            "author": {
                "id": author.id, "role": author.role, "name": name, "first_name": name if company else author.first_name,
                "photo_url": file_url(photo), "verified": bool(profile and profile.verified_badge),
                "phone": phone,
            },
            "company": None if company is None else {
                "id": company.id, "name": company.name, "verification": company.verification_status,
                "logo_url": file_url(company.logo),
            },
            # Le CV joint à une demande n'est proposé qu'aux membres connectés.
            "cv": file_out(p.cv) if viewer else None,
            "status": "hidden" if hidden else p.status.value,
            "publication_status": p.status,
            "moderation_reason": p.moderation_reason if private else "",
            "likes_count": likes.get(p.id, 0),
            "comments_count": comments.get(p.id, 0),
            "applications_count": applications.get(p.id, 0) if private else None,
            "liked": p.id in liked, "favorite": p.id in favorite, "applied": p.id in applied,
        }
        out.append(data)
    return out
