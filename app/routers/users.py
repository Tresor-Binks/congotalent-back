from fastapi import APIRouter

from app.core.dependencies import DB, CurrentUser, Personal, Viewer
from app.core.errors import forbidden, not_found
from app.models import NotificationPreference, ProfileEntry, User
from app.models.enums import AccountStatus, ReferenceKind
from app.schemas.account import MeOut, PreferencesIn, UserOut, UserUpdateIn
from app.services import accounts
from app.services.common import check_reference, log

router = APIRouter(prefix="/users", tags=["Profils personnels"])


@router.patch("/me", response_model=MeOut, summary="Modifier son profil personnel et sa confidentialité")
def update_me(data: UserUpdateIn, user: Personal, db: DB):
    changes = data.model_dump(exclude_unset=True, exclude_none=True, exclude={"experiences", "educations"})
    if "city" in changes and changes["city"] != user.city:
        check_reference(db, ReferenceKind.city, changes["city"], "city")
    for key, value in changes.items():
        setattr(user if key in {"first_name", "last_name", "phone", "city"} else user.profile, key, value)
    for field, kind in (("experiences", "experience"), ("educations", "education")):
        entries = getattr(data, field)
        if entries is not None:
            for old in [e for e in user.entries if e.kind == kind]:
                user.entries.remove(old)
            user.entries.extend(
                ProfileEntry(kind=kind, position=i, **e.model_dump()) for i, e in enumerate(entries))
    log(db, "Compte", "Modification", user.id, f"Profil mis à jour : {user.full_name}.")
    db.commit()
    db.expire(user, ["entries"])
    return accounts.me_out(db, user)


@router.put("/me/notification-preferences", response_model=MeOut,
            summary="Activer ou couper des types de notifications")
def preferences(data: PreferencesIn, user: CurrentUser, db: DB):
    if user.is_admin:
        raise forbidden("Sans objet pour l'administrateur.", "role_forbidden")
    for type, enabled in data.preferences.items():
        row = db.get(NotificationPreference, (user.id, type))
        if row is None:
            db.add(NotificationPreference(user_id=user.id, type=type, enabled=enabled))
        else:
            row.enabled = enabled
    db.commit()
    return accounts.me_out(db, user)


@router.get("/{user_id}", response_model=UserOut, summary="Profil d'un particulier (selon sa confidentialité)")
def get_user(user_id: int, viewer: Viewer, db: DB):
    user = db.get(User, user_id)
    hidden = user is not None and user.status == AccountStatus.suspended and not (viewer and viewer.is_admin)
    # Les entreprises ont leur propre route ; les administrateurs n'ont pas de profil public.
    if user is None or user.profile is None or hidden:
        raise not_found("Profil introuvable.")
    return accounts.public_user(db, user, viewer)
