from fastapi import APIRouter, BackgroundTasks, Request, Response
from sqlalchemy import select

from app.core.dependencies import DB, CurrentUser
from app.core.errors import ApiError
from app.models import User
from app.schemas.account import (
    CompanyRegisterIn,
    DeleteAccountIn,
    Email,
    LoginIn,
    MeOut,
    PasswordChangeIn,
    PersonalRegisterIn,
    RefreshIn,
    ResetPasswordIn,
    SessionOut,
    TokenOut,
)
from app.schemas.base import In, Out
from app.services import accounts, auth, reset
from app.utils.rate_limit import login_limiter

router = APIRouter(prefix="/auth", tags=["Authentification"])


class EmailIn(In):
    email: Email


class AvailabilityOut(Out):
    available: bool


def _session(db, user: User) -> dict:
    return {**auth.issue_tokens(db, user), "user": accounts.me_out(db, user)}


@router.post("/register/personal", response_model=SessionOut, status_code=201,
             summary="Inscription d'un particulier (compte actif immédiatement)")
def register_personal(data: PersonalRegisterIn, db: DB):
    return _session(db, auth.register_personal(db, data))


@router.post("/register/company", response_model=SessionOut, status_code=201,
             summary="Inscription d'une entreprise (active et non vérifiée)")
def register_company(data: CompanyRegisterIn, db: DB):
    return _session(db, auth.register_company(db, data))


@router.post("/email-available", response_model=AvailabilityOut, summary="L'adresse est-elle libre ?")
def email_available(data: EmailIn, db: DB):
    return {"available": db.scalar(select(User.id).where(User.email == data.email)) is None}


@router.post("/login", response_model=SessionOut, summary="Connexion")
def login(data: LoginIn, request: Request, db: DB):
    key = f"{request.client.host if request.client else '?'}|{data.email.strip().lower()}"
    login_limiter.check(key)
    try:
        user = auth.authenticate(db, data.email, data.password)
    except ApiError as error:
        if error.code == "invalid_credentials":
            login_limiter.fail(key)
        raise
    login_limiter.reset(key)
    return _session(db, user)


@router.post("/refresh", response_model=TokenOut, summary="Renouveler les jetons (usage unique)")
def refresh(data: RefreshIn, db: DB):
    return auth.rotate(db, data.refresh_token)[1]


@router.post("/logout", status_code=204, summary="Révoquer le jeton de renouvellement")
def logout(data: RefreshIn, db: DB):
    auth.logout(db, data.refresh_token)
    return Response(status_code=204)


@router.get("/me", response_model=MeOut, summary="Compte connecté")
def me(user: CurrentUser, db: DB):
    return accounts.me_out(db, user)


@router.post("/delete-account", status_code=204,
             summary="Supprimer définitivement son compte (mot de passe demandé)")
def delete_account(data: DeleteAccountIn, user: CurrentUser, db: DB):
    auth.delete_own_account(db, user, data.password)
    return Response(status_code=204)


@router.post("/password", response_model=TokenOut,
             summary="Changer le mot de passe (ferme les autres sessions)")
def password(data: PasswordChangeIn, user: CurrentUser, db: DB):
    return auth.change_password(db, user, data.current_password, data.new_password)


@router.post("/forgot-password", status_code=204,
             summary="Envoyer un code de réinitialisation par e-mail")
def forgot_password(data: EmailIn, db: DB, tasks: BackgroundTasks):
    reset.request_code(db, data.email, tasks)
    return Response(status_code=204)


@router.post("/reset-password", status_code=204, summary="Choisir un nouveau mot de passe avec le code")
def reset_password(data: ResetPasswordIn, db: DB):
    reset.use_code(db, data.email, data.code, data.password)
    return Response(status_code=204)
