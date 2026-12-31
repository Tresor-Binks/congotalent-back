"""Favoris, notifications et listes de référence."""

from fastapi import APIRouter, Depends, Response
from sqlalchemy import delete, func, select, update

from app.core import constants
from app.core.dependencies import DB, CurrentUser, Personal
from app.core.errors import ApiError, not_found
from app.database.base import utcnow
from app.models import Favorite, Notification, Post, PushSubscription, User
from app.models.enums import NotificationType, ReferenceKind
from app.schemas.account import DeviceIn, DeviceRemoveIn, PushKeyOut
from app.schemas.base import Page
from app.schemas.content import NotificationOut, PostOut, ReferenceOut, UnreadOut
from app.services import posts, push
from app.services.common import reference_list
from app.services.files import file_url
from app.utils.pagination import Paging, paginate

router = APIRouter()

CATEGORY = {
    NotificationType.application: "application", NotificationType.status: "application",
    NotificationType.offer: "offer", NotificationType.moderation: "offer",
    NotificationType.interaction: "activity", NotificationType.comment: "activity",
    NotificationType.info: "account", NotificationType.verification: "account",
    NotificationType.admin: "account",
}


@router.get("/favorites", response_model=Page[PostOut], tags=["Favoris"], summary="Mes favoris")
def favorites(user: Personal, db: DB, paging: Paging = Depends()):
    # Les annonces masquées, en brouillon ou d'un compte suspendu disparaissent de la liste.
    query = (posts.base_query().join(Favorite, (Favorite.post_id == Post.id) & (Favorite.user_id == user.id))
             .where(posts.visible_to_others_clause())
             .order_by(Favorite.created_at.desc(), Post.id.desc()))
    return paginate(db, query, paging, lambda rows: posts.serialize(db, rows, user))


def _notification(db, n: Notification, role) -> dict:
    actor = db.get(User, n.actor_id) if n.actor_id else None
    company = actor.company if actor else None
    photo = company.logo if company else (actor.profile.photo if actor and actor.profile else None)
    return {
        "actor_name": actor.display_name if actor else None, "actor_photo_url": file_url(photo),
        "actor_company_id": company.id if company else None,
        "id": n.id, "user_id": n.user_id, "role": role, "type": n.type, "category": CATEGORY[n.type],
        "title": n.title, "body": n.body, "route": n.route, "actor_id": n.actor_id, "post_id": n.post_id,
        "status": n.application_status, "read": n.read_at is not None, "created_at": n.created_at,
    }


def _unread(db, user_id: int) -> dict:
    return {"unread": db.scalar(select(func.count()).where(
        Notification.user_id == user_id, Notification.read_at.is_(None)))}


@router.get("/notifications", response_model=Page[NotificationOut], tags=["Notifications"],
            summary="Mes notifications")
def notifications(user: CurrentUser, db: DB, unreadOnly: bool = False, paging: Paging = Depends()):
    query = select(Notification).where(Notification.user_id == user.id)
    if unreadOnly:
        query = query.where(Notification.read_at.is_(None))
    query = query.order_by(Notification.created_at.desc(), Notification.id.desc())
    return paginate(db, query, paging, lambda rows: [_notification(db, n, user.role) for n in rows])


@router.get("/notifications/unread-count", response_model=UnreadOut, tags=["Notifications"],
            summary="Nombre de notifications non lues")
def unread(user: CurrentUser, db: DB):
    return _unread(db, user.id)


@router.post("/notifications/read-all", response_model=UnreadOut, tags=["Notifications"],
             summary="Tout marquer comme lu")
def read_all(user: CurrentUser, db: DB):
    db.execute(update(Notification)
               .where(Notification.user_id == user.id, Notification.read_at.is_(None))
               .values(read_at=utcnow()))
    db.commit()
    return _unread(db, user.id)


def _own(db, user_id: int, notification_id: int) -> Notification:
    row = db.get(Notification, notification_id)
    if row is None or row.user_id != user_id:
        raise not_found("Notification introuvable.")
    return row


@router.post("/notifications/{notification_id}/read", response_model=UnreadOut, tags=["Notifications"],
             summary="Marquer comme lue")
def read(notification_id: int, user: CurrentUser, db: DB):
    row = _own(db, user.id, notification_id)
    row.read_at = row.read_at or utcnow()
    db.commit()
    return _unread(db, user.id)


@router.delete("/notifications/{notification_id}", status_code=204, tags=["Notifications"],
               summary="Supprimer")
def remove(notification_id: int, user: CurrentUser, db: DB):
    db.execute(delete(Notification).where(Notification.id == _own(db, user.id, notification_id).id))
    db.commit()
    return Response(status_code=204)


@router.get("/reference", response_model=ReferenceOut, tags=["Listes de référence"],
            summary="Secteurs, villes, contrats et autres listes des formulaires")
def reference(db: DB):
    return {
        "sectors": reference_list(db, ReferenceKind.sector),
        "cities": reference_list(db, ReferenceKind.city),
        "contracts": reference_list(db, ReferenceKind.contract),
        "experience_levels": constants.EXPERIENCE_LEVELS,
        "availabilities": constants.AVAILABILITIES,
        "company_sizes": constants.COMPANY_SIZES,
        "legal_forms": constants.LEGAL_FORMS,
        "study_levels": constants.STUDY_LEVELS,
        "report_reasons": constants.REPORT_REASONS,
    }


@router.get("/push/public-key", response_model=PushKeyOut, tags=["Notifications"],
            summary="Clé publique nécessaire à l'abonnement aux notifications push")
def push_key():
    private = push.private_key()
    if not private:
        raise ApiError(503, "push_unavailable", "Les notifications push ne sont pas configurées.")
    return {"public_key": push.public_key(private)}


@router.post("/devices", status_code=204, tags=["Notifications"],
             summary="Recevoir les notifications push sur cet appareil")
def add_device(data: DeviceIn, user: CurrentUser, db: DB):
    # Un appareil n'est lié qu'au dernier compte qui s'y est connecté.
    db.execute(delete(PushSubscription).where(PushSubscription.endpoint == data.endpoint))
    db.add(PushSubscription(user_id=user.id, endpoint=data.endpoint, p256dh=data.p256dh, auth=data.auth))
    db.commit()
    return Response(status_code=204)


@router.post("/devices/remove", status_code=204, tags=["Notifications"],
             summary="Ne plus recevoir de notifications sur cet appareil")
def remove_device(data: DeviceRemoveIn, user: CurrentUser, db: DB):
    db.execute(delete(PushSubscription).where(PushSubscription.endpoint == data.endpoint,
                                              PushSubscription.user_id == user.id))
    db.commit()
    return Response(status_code=204)
