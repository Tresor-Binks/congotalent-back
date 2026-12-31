"""Commandes d'initialisation :  python -m app.cli  init | create-admin | reset-password"""

import argparse
import getpass
import sys

from sqlalchemy import select

from app.core import constants, security
from app.core.config import get_settings
from app.database.connection import get_sessionmaker
from app.models import ReferenceValue, User
from app.models.enums import ReferenceKind, Role
from app.services.push import new_private_key


def init_reference(db) -> None:
    """Listes de départ. Ne touche pas aux listes déjà modifiées par l'administrateur."""
    for kind, values in ((ReferenceKind.sector, constants.SECTORS), (ReferenceKind.city, constants.CITIES),
                         (ReferenceKind.contract, constants.CONTRACTS)):
        if db.scalar(select(ReferenceValue.id).where(ReferenceValue.kind == kind).limit(1)) is None:
            db.add_all(ReferenceValue(kind=kind, label=v, position=i) for i, v in enumerate(values))
    db.commit()


def create_admin(db, email: str, password: str) -> bool:
    """Seule façon de créer un administrateur. Renvoie False s'il existe déjà."""
    settings = get_settings()
    email = email.strip().lower()
    if not email or not password:
        raise SystemExit("Renseignez ADMIN_EMAIL et ADMIN_PASSWORD dans l'environnement.")
    if problem := security.password_problem(password):
        raise SystemExit(f"ADMIN_PASSWORD : {problem}")
    if settings.app_env == "production" and len(password) < 12:
        raise SystemExit("En production : un mot de passe d'au moins 12 caractères.")
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        if existing.role != Role.admin:
            raise SystemExit("Cette adresse appartient à un compte non administrateur.")
        return False
    db.add(User(role=Role.admin, email=email, password_hash=security.hash_password(password),
                first_name="Administrateur", last_name="CongoTalent", phone="", city=constants.CITIES[1]))
    db.commit()
    return True


def reset_password(db, email: str, password: str) -> None:
    """Dépannage d'un mot de passe oublié. Ferme toutes les sessions du compte."""
    from app.services.auth import revoke_all

    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None:
        raise SystemExit("Aucun compte avec cette adresse.")
    if problem := security.password_problem(password):
        raise SystemExit(problem)
    user.password_hash = security.hash_password(password)
    user.token_version += 1
    revoke_all(db, user.id)
    db.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialisation de CongoTalent")
    parser.add_argument("command", choices=["init", "create-admin", "reset-password", "vapid-key"])
    parser.add_argument("email", nargs="?", help="Compte visé par reset-password")
    args = parser.parse_args()
    if args.command == "vapid-key":
        # À écrire une seule fois dans .env : changer de clé annule les abonnements.
        print(f"VAPID_PRIVATE_KEY={new_private_key()}")
        return
    settings = get_settings()
    with get_sessionmaker()() as db:
        init_reference(db)
        if args.command == "init":
            print("Listes de référence prêtes.")
        elif args.command == "create-admin":
            made = create_admin(db, settings.admin_email, settings.admin_password.get_secret_value())
            print("Administrateur créé." if made else "Cet administrateur existe déjà.")
        else:
            if not args.email:
                raise SystemExit("Usage : python -m app.cli reset-password adresse@exemple.cg")
            reset_password(db, args.email, getpass.getpass("Nouveau mot de passe : "))
            print("Mot de passe remplacé ; les sessions ouvertes sont fermées.")


if __name__ == "__main__":
    sys.exit(main())
