"""Inscription, connexion, jetons et mot de passe."""

from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import get_settings
from app.core.dependencies import suspended_error
from app.core.errors import bad_request, conflict, unauthorized
from app.database.base import utcnow
from app.models import CompanyProfile, PersonalProfile, RefreshToken, User
from app.models.enums import AccountStatus, NotificationType, ReferenceKind, Role
from app.schemas.account import EMAIL_PATTERN, CompanyRegisterIn, PersonalRegisterIn
from app.services.common import check_reference, log, notify, notify_admins
from app.services.files import paths_of_owner

EMAIL_TAKEN = "Un compte existe déjà avec cette adresse e-mail."


def _new_user(db: Session, user: User) -> None:
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise conflict(EMAIL_TAKEN, "email_taken") from None


def _ensure_free(db: Session, email: str) -> None:
    if db.scalar(select(User.id).where(User.email == email)):
        raise conflict(EMAIL_TAKEN, "email_taken")


def register_personal(db: Session, data: PersonalRegisterIn) -> User:
    check_reference(db, ReferenceKind.city, data.city, "city")
    _ensure_free(db, data.email)
    user = User(
        role=Role.personal, email=data.email, password_hash=security.hash_password(data.password),
        first_name=data.first_name, last_name=data.last_name, phone=data.phone, city=data.city,
        profile=PersonalProfile(gender=data.gender), company=None,
    )
    _new_user(db, user)
    notify(db, user.id, NotificationType.info, "Bienvenue sur CongoTalent",
           "Complétez votre profil et ajoutez votre CV pour postuler en un instant.", route="/profile/edit")
    notify_admins(db, "Nouvelle inscription", f"{user.full_name} a créé un compte personnel.",
                  route=f"/admin/user/{user.id}", actor_id=user.id)
    log(db, "Compte", "Inscription", user.id, f"Compte personnel créé : {user.full_name}.")
    db.commit()
    return user


def register_company(db: Session, data: CompanyRegisterIn) -> User:
    """Le compte est actif tout de suite ; la vérification (facultative) reste « unverified »."""
    check_reference(db, ReferenceKind.city, data.city, "city")
    check_reference(db, ReferenceKind.sector, data.sector, "sector")
    _ensure_free(db, data.email)
    user = User(
        role=Role.company, email=data.email, password_hash=security.hash_password(data.password),
        first_name=data.representative[:80], last_name="", phone=data.phone, city=data.city,
        profile=None, company=CompanyProfile(**data.model_dump(exclude={"password"})),
    )
    _new_user(db, user)
    notify(db, user.id, NotificationType.info, "Bienvenue sur CongoTalent",
           "Votre compte est actif : vous pouvez publier vos offres dès maintenant.", route="/pro")
    notify_admins(db, "Nouvelle entreprise", f"{user.company.name} a créé un compte entreprise.",
                  route=f"/admin/company/{user.company.id}", actor_id=user.id)
    log(db, "Compte", "Inscription", user.id, f"Compte entreprise créé : {user.company.name}.")
    db.commit()
    return user


def issue_tokens(db: Session, user: User) -> dict:
    refresh = security.new_refresh_token()
    days = get_settings().refresh_token_days
    db.add(RefreshToken(
        user_id=user.id, token_hash=security.token_digest(refresh),
        expires_at=utcnow() + timedelta(days=days),
    ))
    db.commit()
    return {
        "access_token": security.create_access_token(user.id, user.token_version),
        "refresh_token": refresh,
        "expires_in": get_settings().access_token_minutes * 60,
    }


def authenticate(db: Session, email: str, password: str) -> User:
    # La collation MySQL confond accents, pleine chasse et caractères invisibles : seule une adresse
    # ASCII bien formée est recherchée, sinon les essais échapperaient au compteur.
    email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == email)) if EMAIL_PATTERN.fullmatch(email) else None
    if not security.verify_password(password, user.password_hash if user else None):
        raise unauthorized("Adresse e-mail ou mot de passe incorrect.", "invalid_credentials")
    if user.status == AccountStatus.suspended:
        raise suspended_error(user)
    user.last_login_at = utcnow()
    log(db, "Compte", "Connexion", user.id, f"{user.display_name} s’est connecté.")
    return user


def revoke_all(db: Session, user_id: int) -> None:
    db.execute(update(RefreshToken)
               .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
               .values(revoked_at=utcnow()))


def rotate(db: Session, refresh_token: str) -> tuple[User, dict]:
    """Chaque jeton de renouvellement ne sert qu'une fois. Sa réutilisation ferme toutes les sessions."""
    invalid_token = unauthorized("Session expirée, reconnectez-vous.", "invalid_refresh_token")
    row = db.scalar(select(RefreshToken)
                    .where(RefreshToken.token_hash == security.token_digest(refresh_token))
                    .with_for_update())
    if row is None:
        raise invalid_token
    user = db.get(User, row.user_id)
    if row.rotated:
        revoke_all(db, user.id)
        user.token_version += 1
        db.commit()
        raise invalid_token
    if row.revoked_at is not None or row.expires_at <= utcnow():
        raise invalid_token
    if user.status == AccountStatus.suspended:
        raise suspended_error(user)
    row.revoked_at, row.rotated = utcnow(), True
    return user, issue_tokens(db, user)


def logout(db: Session, refresh_token: str) -> None:
    db.execute(update(RefreshToken)
               .where(RefreshToken.token_hash == security.token_digest(refresh_token),
                      RefreshToken.revoked_at.is_(None))
               .values(revoked_at=utcnow()))
    db.commit()


def change_password(db: Session, user: User, current: str, new: str) -> dict:
    if not security.verify_password(current, user.password_hash):
        raise bad_request("Le mot de passe actuel est incorrect.", "wrong_password")
    user.password_hash = security.hash_password(new)
    user.token_version += 1
    revoke_all(db, user.id)
    log(db, "Compte", "Modification", user.id, "Mot de passe modifié.")
    return issue_tokens(db, user)


def delete_own_account(db: Session, user: User, password: str) -> None:
    """Efface le compte, ses publications, candidatures et fichiers."""
    if user.is_admin:
        raise bad_request("Un compte administrateur ne se supprime pas depuis l'application.", "admin_protected")
    if not security.verify_password(password, user.password_hash):
        raise bad_request("Le mot de passe est incorrect.", "wrong_password")
    name, paths = user.display_name, paths_of_owner(db, user.id)
    db.delete(user)
    log(db, "Compte", "Suppression", None, f"Compte supprimé par son titulaire : {name}.")
    db.commit()
    for path in paths:
        path.unlink(missing_ok=True)
