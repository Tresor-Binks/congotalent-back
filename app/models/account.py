from datetime import datetime

from sqlalchemy import JSON, BigInteger, ForeignKey, Index, String, Text, false, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Created, Timestamps, UTCDateTime
from app.models.common import Base, enum_type, fk, pk
from app.models.enums import AccountStatus, FileKind, Gender, Role, VerificationStatus


class User(Timestamps, Base):
    """Compte de connexion, commun aux trois rôles."""

    __tablename__ = "users"
    __table_args__ = (Index(None, "role", "status"), Index(None, "city"), Index(None, "created_at"))

    id: Mapped[int] = pk()
    role: Mapped[Role] = mapped_column(enum_type(Role))
    email: Mapped[str] = mapped_column(String(190), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    first_name: Mapped[str] = mapped_column(String(80))
    last_name: Mapped[str] = mapped_column(String(80), default="")
    phone: Mapped[str] = mapped_column(String(25))
    city: Mapped[str] = mapped_column(String(80))
    # Activation du compte, indépendante de la vérification d'entreprise.
    status: Mapped[AccountStatus] = mapped_column(enum_type(AccountStatus), default=AccountStatus.active)
    suspension_reason: Mapped[str] = mapped_column(String(500), default="")
    suspended_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    suspended_by_id: Mapped[int | None] = fk("users.id", "SET NULL")
    # Incrémenté pour invalider tous les jetons d'accès déjà émis.
    token_version: Mapped[int] = mapped_column(default=0)
    last_login_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    profile: Mapped["PersonalProfile | None"] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    company: Mapped["CompanyProfile | None"] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True,
        foreign_keys="CompanyProfile.user_id",
    )
    entries: Mapped[list["ProfileEntry"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, order_by="ProfileEntry.position"
    )

    @property
    def is_personal(self) -> bool:
        return self.role == Role.personal

    @property
    def is_company(self) -> bool:
        return self.role == Role.company

    @property
    def is_admin(self) -> bool:
        return self.role == Role.admin

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def display_name(self) -> str:
        return self.company.name if self.company else self.full_name


class StoredFile(Created, Base):
    """Métadonnées d'un fichier. Le contenu est sur disque (UPLOAD_DIR), jamais dans MySQL."""

    __tablename__ = "files"
    __table_args__ = (Index(None, "owner_id", "kind"),)

    id: Mapped[int] = pk()
    owner_id: Mapped[int] = fk("users.id")
    kind: Mapped[FileKind] = mapped_column(enum_type(FileKind))
    original_name: Mapped[str] = mapped_column(String(200))
    storage_path: Mapped[str] = mapped_column(String(255), unique=True)
    content_type: Mapped[str] = mapped_column(String(100))
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    # Retiré par son propriétaire mais conservé car une candidature y renvoie.
    deleted_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


def _file_fk():
    return mapped_column(BigInteger, ForeignKey("files.id", ondelete="SET NULL", use_alter=True))


class PersonalProfile(Timestamps, Base):
    __tablename__ = "personal_profiles"

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, autoincrement=False
    )
    # Vide pour les comptes créés avant que la question soit posée.
    gender: Mapped[Gender | None] = mapped_column(enum_type(Gender))
    headline: Mapped[str] = mapped_column(String(120), default="")
    bio: Mapped[str] = mapped_column(Text, default="")
    skills: Mapped[list] = mapped_column(JSON, default=list)
    certifications: Mapped[list] = mapped_column(JSON, default=list)
    photo_file_id: Mapped[int | None] = _file_fk()
    cv_file_id: Mapped[int | None] = _file_fk()
    phone_public: Mapped[bool] = mapped_column(default=False, server_default=false())
    email_public: Mapped[bool] = mapped_column(default=False, server_default=false())
    profile_searchable: Mapped[bool] = mapped_column(default=True, server_default=true())
    # Badge réservé ; aucune route publique ne le modifie.
    verified_badge: Mapped[bool] = mapped_column(default=False, server_default=false())

    user: Mapped[User] = relationship(back_populates="profile")
    photo: Mapped[StoredFile | None] = relationship(foreign_keys=[photo_file_id], post_update=True)
    cv: Mapped[StoredFile | None] = relationship(foreign_keys=[cv_file_id], post_update=True)


class ProfileEntry(Base):
    """Expériences et formations."""

    __tablename__ = "profile_entries"
    __table_args__ = (Index(None, "user_id", "kind"),)

    id: Mapped[int] = pk()
    user_id: Mapped[int] = fk("users.id")
    kind: Mapped[str] = mapped_column(String(12))  # experience | education
    title: Mapped[str] = mapped_column(String(150))
    place: Mapped[str] = mapped_column(String(150), default="")
    period: Mapped[str] = mapped_column(String(60), default="")
    details: Mapped[str] = mapped_column(Text, default="")
    position: Mapped[int] = mapped_column(default=0)


class CompanyProfile(Timestamps, Base):
    __tablename__ = "companies"
    __table_args__ = (Index(None, "verification_status"), Index(None, "sector"), Index(None, "city"))

    id: Mapped[int] = pk()
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), unique=True
    )
    name: Mapped[str] = mapped_column(String(150))
    legal_name: Mapped[str] = mapped_column(String(180))
    email: Mapped[str] = mapped_column(String(190))
    phone: Mapped[str] = mapped_column(String(25))
    sector: Mapped[str] = mapped_column(String(80))
    city: Mapped[str] = mapped_column(String(80))
    address: Mapped[str] = mapped_column(String(255))
    legal_form: Mapped[str] = mapped_column(String(60))
    rccm: Mapped[str] = mapped_column(String(80))
    niu: Mapped[str] = mapped_column(String(80), default="")
    representative: Mapped[str] = mapped_column(String(150))
    representative_role: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text)
    presentation: Mapped[str] = mapped_column(Text, default="")
    missions: Mapped[str] = mapped_column(Text, default="")
    size: Mapped[str] = mapped_column(String(60), default="")
    website: Mapped[str] = mapped_column(String(200), default="")
    socials: Mapped[str] = mapped_column(String(200), default="")
    logo_file_id: Mapped[int | None] = _file_fk()
    cover_file_id: Mapped[int | None] = _file_fk()

    verification_status: Mapped[VerificationStatus] = mapped_column(
        enum_type(VerificationStatus), default=VerificationStatus.unverified
    )
    rejection_reason: Mapped[str] = mapped_column(String(500), default="")
    verification_decided_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    verification_decided_by_id: Mapped[int | None] = fk("users.id", "SET NULL")

    user: Mapped[User] = relationship(back_populates="company", foreign_keys=[user_id])
    logo: Mapped[StoredFile | None] = relationship(foreign_keys=[logo_file_id], post_update=True)
    cover: Mapped[StoredFile | None] = relationship(foreign_keys=[cover_file_id], post_update=True)


class RefreshToken(Created, Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[int] = pk()
    user_id: Mapped[int] = fk("users.id", index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime)
    revoked_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    # Échangé contre un nouveau jeton : le revoir signale un vol.
    rotated: Mapped[bool] = mapped_column(default=False, server_default=false())


class PasswordReset(Base):
    """Code envoyé par e-mail pour un mot de passe oublié (un seul par compte)."""

    __tablename__ = "password_resets"

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, autoincrement=False
    )
    code_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime)
    sent_at: Mapped[datetime] = mapped_column(UTCDateTime)
    attempts: Mapped[int] = mapped_column(default=0)


class PushSubscription(Created, Base):
    """Navigateur ou application installée qui reçoit les notifications d'un compte."""

    __tablename__ = "push_subscriptions"

    id: Mapped[int] = pk()
    user_id: Mapped[int] = fk("users.id", index=True)
    endpoint: Mapped[str] = mapped_column(String(700), unique=True)
    p256dh: Mapped[str] = mapped_column(String(120))
    auth: Mapped[str] = mapped_column(String(50))
