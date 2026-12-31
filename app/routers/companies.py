from fastapi import APIRouter, Query
from sqlalchemy import select

from app.core.dependencies import DB, CompanyUser, Viewer
from app.core.errors import not_found
from app.models import CompanyProfile
from app.models.enums import AccountStatus, ReferenceKind, VerificationStatus
from app.schemas.account import CompanyOut, CompanyPrivateOut, CompanyUpdateIn
from app.schemas.content import CompanyStatsOut
from app.services import accounts, stats
from app.services.common import check_reference, log, notify_admins
from app.services.files import reopen_verification

router = APIRouter(prefix="/companies", tags=["Entreprises"])


@router.get("/me", response_model=CompanyPrivateOut,
            summary="Son profil, son statut de vérification et ses justificatifs")
def mine(user: CompanyUser, db: DB):
    return accounts.company_private(db, user.company)


@router.patch("/me", response_model=CompanyPrivateOut, summary="Modifier son profil professionnel")
def update_mine(data: CompanyUpdateIn, user: CompanyUser, db: DB):
    company = user.company
    changes = data.model_dump(exclude_unset=True, exclude_none=True)
    for field, kind in (("city", ReferenceKind.city), ("sector", ReferenceKind.sector)):
        if field in changes and changes[field] != getattr(company, field):
            check_reference(db, kind, changes[field], field)
    identity = any(f in changes and changes[f] != getattr(company, f) for f in ("legal_name", "rccm", "niu"))
    for key, value in changes.items():
        setattr(company, key, value)
    user.phone, user.city = company.phone, company.city
    if "representative" in changes:
        user.first_name = company.representative[:80]
    # Le badge ne vaut que pour l'identité légale examinée. Rien n'est bloqué pour autant.
    if identity and company.verification_status == VerificationStatus.verified:
        company.verification_status = VerificationStatus.unverified
        notify_admins(db, "Dossier à revoir", f"{company.name} a modifié ses informations légales.",
                      route=f"/admin/company/{company.id}", actor_id=user.id)
    elif identity:
        reopen_verification(db, user)
    log(db, "Compte", "Modification", user.id, f"Profil de {company.name} mis à jour.")
    db.commit()
    return accounts.company_private(db, company)


@router.get("/me/stats", response_model=CompanyStatsOut, summary="Tableau de bord recrutement")
def my_stats(user: CompanyUser, db: DB, period: str = Query("30", pattern="^(7|30|90|all)$")):
    return stats.company(db, user, period)


@router.get("/{company_id}", response_model=CompanyOut, summary="Profil public d'une entreprise")
def get_company(company_id: int, viewer: Viewer, db: DB):
    company = db.scalar(select(CompanyProfile).where(CompanyProfile.id == company_id))
    admin_or_self = viewer is not None and company is not None and (viewer.is_admin or viewer.id == company.user_id)
    if company is None or (company.user.status == AccountStatus.suspended and not admin_or_self):
        raise not_found("Entreprise introuvable.")
    return accounts.company_public(db, company)
