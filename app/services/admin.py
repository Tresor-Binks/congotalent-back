"""Supervision : suspension, vérification, modération. Chaque action est journalisée."""

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.errors import conflict, forbidden, not_found
from app.database.base import utcnow
from app.models import CompanyProfile, ReferenceValue, Report, User
from app.models.enums import (
    AccountStatus,
    ModerationStatus,
    NotificationType,
    ReferenceKind,
    ReportStatus,
    VerificationStatus,
)
from app.services import posts
from app.services.auth import revoke_all
from app.services.common import log, notify
from app.services.files import paths_of_owner


def target_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise not_found("Compte introuvable.")
    if user.is_admin:
        raise forbidden("Un compte administrateur ne peut pas être modifié ici.", "admin_protected")
    return user


def company(db: Session, company_id: int) -> CompanyProfile:
    found = db.get(CompanyProfile, company_id)
    if found is None:
        raise not_found("Entreprise introuvable.")
    return found


def suspend(db: Session, admin: User, user_id: int, reason: str) -> User:
    user = target_user(db, user_id)
    if user.status == AccountStatus.suspended:
        raise conflict("Ce compte est déjà suspendu.", "already_suspended")
    user.status = AccountStatus.suspended
    user.suspension_reason, user.suspended_at, user.suspended_by_id = reason, utcnow(), admin.id
    user.token_version += 1
    revoke_all(db, user.id)
    notify(db, user.id, NotificationType.moderation, "Compte suspendu", f"Motif : {reason}")
    log(db, "Modération", "Suspension", user.id, f"{user.display_name} suspendu. Motif : {reason}", admin.id)
    db.commit()
    return user


def reactivate(db: Session, admin: User, user_id: int) -> User:
    user = target_user(db, user_id)
    if user.status == AccountStatus.active:
        raise conflict("Ce compte est déjà actif.", "already_active")
    user.status = AccountStatus.active
    user.suspension_reason, user.suspended_at, user.suspended_by_id = "", None, None
    notify(db, user.id, NotificationType.moderation, "Compte réactivé", "Vos publications sont de nouveau visibles.")
    log(db, "Modération", "Réactivation", user.id, f"{user.display_name} réactivé.", admin.id)
    db.commit()
    return user


def delete_user(db: Session, admin: User, user_id: int) -> None:
    user = target_user(db, user_id)
    name, paths = user.display_name, paths_of_owner(db, user.id)
    db.delete(user)
    log(db, "Modération", "Suppression", None, f"Compte supprimé : {name}.", admin.id)
    db.commit()
    for path in paths:
        path.unlink(missing_ok=True)


def decide_verification(db: Session, admin: User, company_id: int, reason: str | None) -> CompanyProfile:
    """`reason` nul : vérification accordée. Sinon : refus. Le compte reste actif dans les deux cas."""
    item = company(db, company_id)
    verified = reason is None
    item.verification_status = VerificationStatus.verified if verified else VerificationStatus.rejected
    item.rejection_reason = reason or ""
    item.verification_decided_at, item.verification_decided_by_id = utcnow(), admin.id
    if verified:
        notify(db, item.user_id, NotificationType.verification, "Entreprise vérifiée",
               f"{item.name} affiche désormais le badge « Entreprise vérifiée ».",
               route=f"/company/{item.id}", actor_id=item.user_id)
    else:
        notify(db, item.user_id, NotificationType.verification, "Vérification refusée",
               f"{reason} Votre compte et vos offres restent actifs.",
               route="/pro/verification", actor_id=item.user_id)
    log(db, "Vérification", "Vérification" if verified else "Refus", item.user_id,
        f"{item.name} {'vérifiée' if verified else 'refusée : ' + reason}.", admin.id)
    db.commit()
    return item


def hide_post(db: Session, admin: User, post_id: int, reason: str):
    post = posts.get(db, post_id)
    post.moderation_status = ModerationStatus.hidden
    post.moderation_reason, post.moderated_at, post.moderated_by_id = reason, utcnow(), admin.id
    notify(db, post.author_id, NotificationType.moderation, "Publication masquée",
           f"« {post.title} » · Motif : {reason}", route=f"/post/{post.id}", post_id=post.id)
    log(db, "Modération", "Modération", post.author_id, f"Publication masquée : « {post.title} ». {reason}", admin.id)
    db.commit()
    return post


def restore_post(db: Session, admin: User, post_id: int):
    post = posts.get(db, post_id)
    if post.moderation_status == ModerationStatus.visible:
        raise conflict("Cette publication n'est pas masquée.", "not_hidden")
    post.moderation_status = ModerationStatus.visible
    post.moderation_reason, post.moderated_at, post.moderated_by_id = "", utcnow(), admin.id
    notify(db, post.author_id, NotificationType.moderation, "Publication rétablie",
           f"« {post.title} »", route=f"/post/{post.id}", post_id=post.id)
    log(db, "Modération", "Modération", post.author_id, f"Publication rétablie : « {post.title} ».", admin.id)
    db.commit()
    return post


def dismiss_reports(db: Session, admin: User, post_id: int) -> None:
    post = posts.get(db, post_id)
    db.execute(update(Report).where(Report.post_id == post.id, Report.status == ReportStatus.open)
               .values(status=ReportStatus.dismissed, handled_by_id=admin.id, handled_at=utcnow()))
    log(db, "Modération", "Modération", post.author_id, f"Signalements classés : « {post.title} ».", admin.id)
    db.commit()


def delete_post(db: Session, admin: User, post_id: int) -> None:
    post = posts.get(db, post_id)
    author_id, title = post.author_id, post.title
    db.delete(post)
    db.flush()
    notify(db, author_id, NotificationType.moderation, "Publication supprimée",
           f"« {title} » a été supprimée par la modération.")
    log(db, "Modération", "Suppression", author_id, f"« {title} » supprimée par la modération.", admin.id)
    db.commit()


def save_reference(db: Session, admin: User, kind: ReferenceKind, values: list[str]) -> None:
    existing = {r.label: r for r in db.scalars(select(ReferenceValue).where(ReferenceValue.kind == kind))}
    for label, row in existing.items():
        # La collation MySQL confond « Oyo » et « oyo » : on retire avant de recréer.
        if label not in values:
            db.delete(row)
    db.flush()
    for position, label in enumerate(values):
        row = existing.get(label)
        if row is None:
            db.add(ReferenceValue(kind=kind, label=label, position=position))
        else:
            row.position = position
    log(db, "Paramètres", "Modification", None, f"Liste « {kind.value} » modifiée.", admin.id)
    db.commit()
