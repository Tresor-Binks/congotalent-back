"""Mot de passe oublié : code à 6 chiffres envoyé par e-mail, valable 15 minutes."""

import logging
import secrets
import smtplib
import ssl
from datetime import timedelta
from email.message import EmailMessage

from fastapi import BackgroundTasks
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import get_settings
from app.core.errors import ApiError, bad_request
from app.database.base import utcnow
from app.models import PasswordReset, User
from app.models.enums import AccountStatus
from app.services.auth import revoke_all
from app.services.common import log

logger = logging.getLogger("congotalent")
MAX_ATTEMPTS = 5


def send_mail(to: str, subject: str, body: str) -> None:
    s = get_settings()
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = s.mail_from or s.smtp_user, to, subject
    message.set_content(body)
    context = ssl.create_default_context()
    try:
        if s.smtp_port == 465:
            server = smtplib.SMTP_SSL(s.smtp_host, s.smtp_port, timeout=20, context=context)
        else:
            server = smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=20)
            server.starttls(context=context)
        with server:
            if s.smtp_user:
                server.login(s.smtp_user, s.smtp_password.get_secret_value())
            server.send_message(message)
    except (OSError, smtplib.SMTPException) as error:
        logger.error("Envoi d'e-mail impossible : %s", error)


def request_code(db: Session, email: str, tasks: BackgroundTasks) -> None:
    """Même réponse que le compte existe ou non."""
    if not get_settings().smtp_host:
        raise ApiError(503, "email_unavailable", "L'envoi d'e-mails n'est pas encore configuré.")
    user = db.scalar(select(User).where(User.email == email))
    if user is None or user.status != AccountStatus.active:
        return
    row = db.get(PasswordReset, user.id)
    if row is not None and row.sent_at > utcnow() - timedelta(seconds=60):
        return
    code = f"{secrets.randbelow(1_000_000):06d}"
    if row is None:
        row = PasswordReset(user_id=user.id)
        db.add(row)
    row.code_hash, row.attempts = security.token_digest(f"{user.id}:{code}"), 0
    row.sent_at, row.expires_at = utcnow(), utcnow() + timedelta(minutes=15)
    db.commit()
    tasks.add_task(
        send_mail, user.email, "CongoTalent : votre code de réinitialisation",
        f"Bonjour,\n\nVotre code : {code}\nIl est valable 15 minutes.\n\n"
        "Si vous n'êtes pas à l'origine de cette demande, ignorez ce message.\n",
    )


def use_code(db: Session, email: str, code: str, password: str) -> None:
    refused = bad_request("Code incorrect ou expiré.", "invalid_code")
    user = db.scalar(select(User).where(User.email == email))
    row = db.get(PasswordReset, user.id, with_for_update=True) if user else None
    if row is None or row.expires_at <= utcnow() or row.attempts >= MAX_ATTEMPTS:
        raise refused
    if not secrets.compare_digest(row.code_hash, security.token_digest(f"{user.id}:{code}")):
        row.attempts += 1
        db.commit()
        raise refused
    user.password_hash = security.hash_password(password)
    user.token_version += 1
    revoke_all(db, user.id)
    db.delete(row)
    log(db, "Compte", "Modification", user.id, "Mot de passe réinitialisé par e-mail.")
    db.commit()
