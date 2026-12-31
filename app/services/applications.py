"""Candidatures : transmises immédiatement à l'auteur de l'offre."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import conflict, forbidden, not_found
from app.database.base import local_today
from app.models import Application, ApplicationEvent, Post, User
from app.models.enums import (
    AccountStatus,
    ApplicationStatus,
    ModerationStatus,
    NotificationType,
    PostStatus,
)
from app.services import posts
from app.services.common import log, notify
from app.services.files import file_out, file_url, owned_cv

LABELS = {
    ApplicationStatus.pending: "En attente de traitement",
    ApplicationStatus.review: "Étude du dossier",
    ApplicationStatus.interview: "Entretien planifié",
    ApplicationStatus.rejected: "Candidature rejetée",
    ApplicationStatus.accepted: "Offre d'emploi acceptée",
}
CLOSED = "Cette offre n'accepte plus de candidatures."


def apply(db: Session, user: User, post_id: int, message: str, cv_file_id: int | None) -> Application:
    post = posts.get_visible(db, post_id, user)
    if post.author_id == user.id:
        raise forbidden("Vous ne pouvez pas postuler à votre propre offre.", "own_offer")
    if (not post.is_offer or post.status != PostStatus.active
            or post.moderation_status != ModerationStatus.visible
            or post.author.status != AccountStatus.active):
        raise conflict(CLOSED, "offer_closed")
    # Le jour de la date limite est le dernier jour (heure de Brazzaville).
    if post.deadline and local_today() > post.deadline:
        raise conflict("La date limite de candidature est dépassée.", "deadline_passed")
    duplicate = conflict("Vous avez déjà postulé à cette offre.", "already_applied")
    if db.scalar(select(Application.id).where(Application.post_id == post.id, Application.applicant_id == user.id)):
        raise duplicate
    application = Application(
        post=post, applicant=user, message=message,
        cv=owned_cv(db, user, cv_file_id) if cv_file_id else None,
        history=[ApplicationEvent(status=ApplicationStatus.pending, changed_by_id=user.id)],
    )
    db.add(application)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise duplicate from None
    notify(db, post.author_id, NotificationType.application, "Nouvelle candidature reçue",
           f"{user.full_name} a postulé à « {post.title} ».", route=f"/application/{application.id}",
           actor_id=user.id, post_id=post.id, application_status=ApplicationStatus.pending)
    log(db, "Candidature", "Candidature", user.id, f"{user.full_name} → « {post.title} ».")
    db.commit()
    return application


def get_for(db: Session, user: User, application_id: int) -> Application:
    """Visible par le candidat, l'auteur de l'offre et l'administrateur. 404 pour les autres."""
    application = db.get(Application, application_id)
    if application is None or not (
        user.is_admin or application.applicant_id == user.id or application.post.author_id == user.id
    ):
        raise not_found("Candidature introuvable.")
    return application


def set_status(db: Session, user: User, application_id: int, status: ApplicationStatus, note: str) -> Application:
    application = get_for(db, user, application_id)
    post: Post = application.post
    if post.author_id != user.id:
        raise forbidden("Seul l'auteur de l'offre traite les candidatures.", "not_owner")
    if application.status == status:
        return application
    application.status = status
    application.history.append(ApplicationEvent(status=status, note=note, changed_by_id=user.id))
    notify(db, application.applicant_id, NotificationType.status, "Votre candidature a évolué",
           f"« {post.title} » : {LABELS[status]}.{' ' + note if note else ''}",
           route=f"/application/{application.id}", actor_id=user.id, post_id=post.id,
           application_status=status)
    log(db, "Candidature", "Changement de statut", user.id, f"« {post.title} » : {LABELS[status]}.")
    db.commit()
    return application


def serialize(application: Application) -> dict:
    post, applicant = application.post, application.applicant
    profile = applicant.profile
    return {
        "id": application.id, "post_id": post.id, "applicant_id": applicant.id,
        "post": {
            "id": post.id, "title": post.title, "author_id": post.author_id, "city": post.city,
            "employer_name": post.company.name if post.company else post.author.full_name,
            "contract": post.contract,
            "status": "hidden" if post.moderation_status == ModerationStatus.hidden else post.status.value,
        },
        "applicant": {
            "id": applicant.id, "name": applicant.full_name, "city": applicant.city,
            "headline": profile.headline if profile else "",
            "photo_url": file_url(profile.photo) if profile else None,
            # Postuler transmet les coordonnées au recruteur.
            "phone": applicant.phone, "email": applicant.email,
        },
        "message": application.message,
        "cv": file_out(application.cv),
        "status": application.status,
        "history": [{"status": e.status, "at": e.created_at, "note": e.note} for e in application.history],
        "created_at": application.created_at,
    }
