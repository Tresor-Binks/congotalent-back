"""Stockage sur disque : nom aléatoire, type vérifié sur le contenu, métadonnées en base."""

import secrets
import unicodedata
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ApiError, forbidden, not_found
from app.database.base import utcnow
from app.models import Application, CompanyProfile, Post, StoredFile, User
from app.models.enums import (
    AccountStatus,
    FileKind,
    ModerationStatus,
    PostStatus,
    Role,
    VerificationStatus,
)
from app.services.common import log, notify_admins

API_PREFIX = "/api/v1"
PUBLIC_KINDS = {FileKind.photo, FileKind.logo, FileKind.cover}
IMAGE_KINDS = PUBLIC_KINDS
ROLE_KINDS = {
    Role.personal: {FileKind.photo, FileKind.cv, FileKind.attachment, FileKind.document},
    Role.company: {FileKind.logo, FileKind.cover, FileKind.verification},
    Role.admin: set(),
}
MAX_PER_KIND = {FileKind.verification: 3, FileKind.document: 10, FileKind.attachment: 50}
EXTENSIONS = {"application/pdf": ".pdf", "image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}


def sniff(head: bytes) -> str | None:
    if head.startswith(b"%PDF-"):
        return "application/pdf"
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"
    return None


def clean_name(name: str) -> str:
    name = unicodedata.normalize("NFC", Path((name or "").replace("\\", "/")).name)
    name = "".join(c for c in name if c.isprintable() and c not in '"<>:|?*').strip(". ")
    return name[-150:] or "fichier"


def file_url(file: StoredFile | None) -> str | None:
    return None if file is None else f"{API_PREFIX}/files/{file.id}"


def file_out(file: StoredFile | None) -> dict | None:
    if file is None:
        return None
    return {
        "id": file.id, "kind": file.kind, "name": file.original_name, "size": file.size_bytes,
        "content_type": file.content_type, "url": file_url(file), "created_at": file.created_at,
    }


def path_of(file: StoredFile) -> Path:
    return get_settings().upload_dir / file.storage_path


def write_file(db: Session, owner_id: int, kind: FileKind, name: str, data: bytes, content_type: str) -> StoredFile:
    relative = f"{kind.value}/{secrets.token_hex(16)}{EXTENSIONS[content_type]}"
    target = get_settings().upload_dir / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    file = StoredFile(
        owner_id=owner_id, kind=kind, original_name=clean_name(name), storage_path=relative,
        content_type=content_type, size_bytes=len(data),
    )
    db.add(file)
    db.flush()
    return file


def upload(db: Session, user: User, kind: FileKind, upload: UploadFile) -> StoredFile:
    if kind not in ROLE_KINDS[user.role]:
        raise forbidden("Ce type de fichier n'est pas prévu pour votre compte.", "role_forbidden")
    settings = get_settings()
    images_only = kind in IMAGE_KINDS
    limit = (settings.max_image_mb if images_only else settings.max_pdf_mb) * 1024 * 1024
    data = upload.file.read(limit + 1)
    if len(data) > limit:
        raise ApiError(413, "file_too_large", f"Fichier trop volumineux ({limit // 1024 // 1024} Mo maximum).")
    content_type = sniff(data[:16])
    allowed = (
        {"image/jpeg", "image/png", "image/webp"} if images_only
        else {"application/pdf", "image/jpeg", "image/png"} if kind == FileKind.verification
        else {"application/pdf"}
    )
    if content_type not in allowed:
        expected = "une image JPEG, PNG ou WebP" if images_only else (
            "un PDF, JPEG ou PNG" if kind == FileKind.verification else "un PDF")
        raise ApiError(415, "unsupported_file", f"Choisissez {expected}.")

    if kind in MAX_PER_KIND:
        count = db.scalar(select(func.count()).where(
            StoredFile.owner_id == user.id, StoredFile.kind == kind, StoredFile.deleted_at.is_(None)))
        if count >= MAX_PER_KIND[kind]:
            raise ApiError(409, "too_many_files", f"{MAX_PER_KIND[kind]} fichiers maximum.")

    file = write_file(db, user.id, kind, upload.filename or "", data, content_type)
    previous = None
    if kind == FileKind.photo:
        previous, user.profile.photo = user.profile.photo, file
    elif kind == FileKind.cv:
        previous, user.profile.cv = user.profile.cv, file
    elif kind == FileKind.logo:
        previous, user.company.logo = user.company.logo, file
    elif kind == FileKind.cover:
        previous, user.company.cover = user.company.cover, file
    elif kind == FileKind.verification:
        reopen_verification(db, user)
    db.flush()
    stale = retire(db, previous) if previous else None
    db.commit()
    if stale:
        stale.unlink(missing_ok=True)
    return file


def reopen_verification(db: Session, user: User) -> None:
    """Un dossier refusé puis complété redevient « non vérifié ». Le compte n'est pas affecté."""
    company: CompanyProfile = user.company
    if company.verification_status == VerificationStatus.rejected:
        company.verification_status = VerificationStatus.unverified
        company.rejection_reason = ""
        notify_admins(db, "Dossier mis à jour", f"{company.name} a complété son dossier.",
                      route=f"/admin/company/{company.id}", actor_id=user.id)
        log(db, "Vérification", "Nouvel envoi", user.id, f"{company.name} : dossier complété.")


def _referenced(db: Session, file_id: int) -> bool:
    return bool(
        db.scalar(select(func.count()).where(Application.cv_file_id == file_id))
        or db.scalar(select(func.count()).where(Post.cv_file_id == file_id))
    )


def retire(db: Session, file: StoredFile) -> Path | None:
    """Supprime le fichier, ou le masque s'il accompagne une candidature ou une demande.
    Renvoie le chemin à effacer du disque après validation de la transaction."""
    if _referenced(db, file.id):
        file.deleted_at = utcnow()
        return None
    path = path_of(file)
    db.delete(file)
    return path


def remove(db: Session, user: User, file_id: int) -> None:
    file = db.get(StoredFile, file_id)
    in_request = file is not None and db.scalar(select(func.count()).where(Post.cv_file_id == file.id))
    if file is None or file.owner_id != user.id or (file.deleted_at and not in_request):
        raise not_found("Fichier introuvable.")
    profile = user.profile or user.company
    for attribute in ("photo_file_id", "cv_file_id", "logo_file_id", "cover_file_id"):
        if getattr(profile, attribute, None) == file.id:
            setattr(profile, attribute, None)
    # Un retrait explicite enlève aussi le CV des demandes publiées. Les candidatures déjà
    # envoyées le conservent pour leur destinataire.
    db.execute(update(Post).where(Post.cv_file_id == file.id).values(cv_file_id=None))
    db.flush()
    db.expire(profile)
    path = retire(db, file)
    db.commit()
    if path:
        path.unlink(missing_ok=True)


def get_for_download(db: Session, viewer: User | None, file_id: int) -> StoredFile:
    """404 aussi quand l'accès est refusé, pour ne pas révéler l'existence du fichier."""
    file = db.get(StoredFile, file_id)
    if file is None or not _can_read(db, viewer, file) or not path_of(file).is_file():
        raise not_found("Fichier introuvable.")
    return file


def _can_read(db: Session, viewer: User | None, file: StoredFile) -> bool:
    if viewer is not None and (viewer.id == file.owner_id or viewer.is_admin):
        return True
    if file.kind in PUBLIC_KINDS:
        return file.deleted_at is None
    if viewer is None or file.kind in {FileKind.document, FileKind.verification}:
        return False
    # Destinataire d'une candidature accompagnée de ce CV.
    if db.scalar(select(func.count()).select_from(Application).join(Post, Post.id == Application.post_id)
                 .where(Application.cv_file_id == file.id, Post.author_id == viewer.id)):
        return True
    # CV joint à une demande d'emploi publiquement visible.
    return bool(db.scalar(
        select(func.count()).select_from(Post).join(User, User.id == Post.author_id).where(
            Post.cv_file_id == file.id, Post.status == PostStatus.active,
            Post.moderation_status == ModerationStatus.visible, User.status == AccountStatus.active)
    ))


def owned_cv(db: Session, user: User, file_id: int) -> StoredFile:
    file = db.get(StoredFile, file_id)
    if file is None or file.owner_id != user.id or file.deleted_at or file.kind not in {FileKind.cv, FileKind.attachment}:
        raise not_found("CV introuvable.")
    return file


def paths_of_owner(db: Session, user_id: int) -> list[Path]:
    return [path_of(f) for f in db.scalars(select(StoredFile).where(StoredFile.owner_id == user_id))]


__all__ = ["upload", "remove", "get_for_download", "file_out", "file_url", "owned_cv", "path_of", "paths_of_owner", "write_file", "reopen_verification"]
