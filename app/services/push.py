"""Notifications push : standard Web Push (VAPID), gratuit et sans compte tiers.

Chaque notification enregistrée est aussi envoyée aux appareils abonnés du
destinataire, après validation de la transaction et hors de la requête. Sans
VAPID_PRIVATE_KEY, rien n'est envoyé.
"""

import base64
import json
import logging
from concurrent.futures import ThreadPoolExecutor

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from pywebpush import WebPushException, webpush
from sqlalchemy import delete, event, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.connection import get_sessionmaker
from app.models import Notification, PushSubscription, User
from app.models.enums import AccountStatus

logger = logging.getLogger("congotalent")
_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="push")


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def private_key() -> str:
    return get_settings().vapid_private_key.get_secret_value().strip()


def new_private_key() -> str:
    number = ec.generate_private_key(ec.SECP256R1()).private_numbers().private_value
    return _b64(number.to_bytes(32, "big"))


def public_key(private: str) -> str:
    """Clé transmise aux navigateurs, déduite de la clé privée."""
    raw = base64.urlsafe_b64decode(private + "=" * (-len(private) % 4))
    key = ec.derive_private_key(int.from_bytes(raw, "big"), ec.SECP256R1())
    return _b64(key.public_key().public_bytes(serialization.Encoding.X962,
                                              serialization.PublicFormat.UncompressedPoint))


def send(subscription: dict, title: str, body: str, route: str) -> bool:
    """Renvoie False si l'abonnement n'existe plus (désinstallation, autorisation retirée)."""
    settings = get_settings()
    subject = settings.vapid_subject or f"mailto:{settings.support_email or 'contact@example.com'}"
    try:
        webpush(subscription, json.dumps({"title": title, "body": body, "route": route}),
                vapid_private_key=private_key(), vapid_claims={"sub": subject},
                ttl=86400, timeout=20)
    except WebPushException as error:
        if error.response is not None and error.response.status_code in (404, 410):
            return False
        raise
    return True


def deliver(items: list[tuple[int, str, str, str]]) -> None:
    try:
        with get_sessionmaker()() as db:
            for user_id, title, body, route in items:
                rows = db.scalars(
                    select(PushSubscription).join(User, User.id == PushSubscription.user_id)
                    .where(PushSubscription.user_id == user_id, User.status == AccountStatus.active)
                ).all()
                for row in rows:
                    info = {"endpoint": row.endpoint, "keys": {"p256dh": row.p256dh, "auth": row.auth}}
                    try:
                        if not send(info, title, body, route):
                            db.execute(delete(PushSubscription).where(PushSubscription.id == row.id))
                            db.commit()
                    except Exception:  # Un appareil en échec n'arrête pas les autres.
                        logger.exception("Envoi push impossible")
    except Exception:  # Un envoi raté ne doit jamais affecter l'application.
        logger.exception("Envoi push impossible")


def _collect(session: Session, _context) -> None:
    for row in session.new:
        if isinstance(row, Notification):
            session.info.setdefault("push", []).append(
                (row.user_id, row.title, row.body, row.route or "/notifications"))


def _dispatch(session: Session) -> None:
    items = session.info.pop("push", None)
    if items and private_key():
        _pool.submit(deliver, items)


def _discard(session: Session) -> None:
    session.info.pop("push", None)


def install() -> None:
    if not event.contains(Session, "after_flush", _collect):
        event.listen(Session, "after_flush", _collect)
        event.listen(Session, "after_commit", _dispatch)
        event.listen(Session, "after_rollback", _discard)
