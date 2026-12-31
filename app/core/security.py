"""Hachage Argon2id des mots de passe, jetons JWT d'accès et jetons de renouvellement."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError

from app.core.config import get_settings

_hasher = PasswordHasher()
ALGORITHM = "HS256"
# Sert à égaliser le temps de réponse quand l'e-mail n'existe pas.
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(16))


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    try:
        ok = _hasher.verify(password_hash or _DUMMY_HASH, password)
    except (Argon2Error, InvalidHashError):
        return False
    return ok and password_hash is not None


def password_problem(password: str) -> str | None:
    """Mêmes règles que le formulaire Flutter."""
    if len(password) < 8:
        return "8 caractères minimum."
    if len(password) > 128:
        return "128 caractères maximum."
    if not any("A" <= c <= "Z" for c in password) or not any(c.isdigit() for c in password):
        return "Ajoutez au moins une majuscule et un chiffre."
    return None


def create_access_token(user_id: int, token_version: int) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "tv": token_version,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=get_settings().access_token_minutes),
    }
    return jwt.encode(payload, get_settings().jwt_secret.get_secret_value(), algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    """Lève jwt.InvalidTokenError si le jeton est invalide ou expiré."""
    payload = jwt.decode(
        token,
        get_settings().jwt_secret.get_secret_value(),
        algorithms=[ALGORITHM],
        options={"require": ["exp", "sub", "tv"]},
    )
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("type de jeton inattendu")
    return payload


def new_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
