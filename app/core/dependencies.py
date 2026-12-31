"""Authentification et permissions. Le rôle est toujours relu en base, jamais pris du client."""

from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core import security
from app.core.errors import forbidden, unauthorized
from app.database.connection import get_db
from app.models import User
from app.models.enums import AccountStatus, Role

bearer = HTTPBearer(auto_error=False, description="Jeton d'accès obtenu via /api/v1/auth/login")
DB = Annotated[Session, Depends(get_db)]


def suspended_error(user: User):
    reason = f" Motif : {user.suspension_reason}" if user.suspension_reason else ""
    return forbidden(f"Ce compte est suspendu par l'administrateur.{reason}", "account_suspended")


def optional_user(
    db: DB, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]
) -> User | None:
    """Visiteur autorisé ; un jeton fourni doit toutefois être valide."""
    if credentials is None:
        return None
    try:
        payload = security.decode_access_token(credentials.credentials)
        user = db.get(User, int(payload["sub"]))
    except (jwt.InvalidTokenError, ValueError):
        raise unauthorized("Session expirée ou invalide.", "invalid_token") from None
    if user is None or user.token_version != payload["tv"]:
        raise unauthorized("Session expirée ou invalide.", "invalid_token")
    if user.status == AccountStatus.suspended:
        raise suspended_error(user)
    return user


def current_user(user: Annotated[User | None, Depends(optional_user)]) -> User:
    if user is None:
        raise unauthorized()
    return user


def require(*roles: Role, message: str = "Action non autorisée pour ce type de compte."):
    def check(user: Annotated[User, Depends(current_user)]) -> User:
        if user.role not in roles:
            raise forbidden(message, "role_forbidden")
        return user

    return check


Viewer = Annotated[User | None, Depends(optional_user)]
CurrentUser = Annotated[User, Depends(current_user)]
Personal = Annotated[User, Depends(require(Role.personal, message="Réservé aux comptes personnels."))]
CompanyUser = Annotated[User, Depends(require(Role.company, message="Réservé aux comptes entreprise."))]
Admin = Annotated[User, Depends(require(Role.admin, message="Action réservée à l'administrateur."))]
Member = Annotated[User, Depends(require(Role.personal, Role.company, message="Action réservée aux membres."))]
