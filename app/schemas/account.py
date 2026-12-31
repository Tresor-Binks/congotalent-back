import re
from datetime import datetime
from typing import Literal
from urllib.parse import urlsplit

from pydantic import AfterValidator, Field, field_validator
from typing_extensions import Annotated

from app.core.security import password_problem
from app.models.enums import AccountStatus, FileKind, Gender, NotificationType, Role, VerificationStatus
from app.schemas.base import Id, In, Out, text


PUSH_HOSTS = (".googleapis.com", ".push.apple.com", ".push.services.mozilla.com", ".notify.windows.com")


def _phone(value: str) -> str:
    if not re.fullmatch(r"\d{9,15}", re.sub(r"[\s+().-]", "", value)):
        raise ValueError("Exemple : +242 06 123 45 67")
    return value


def _password(value: str) -> str:
    if problem := password_problem(value):
        raise ValueError(problem)
    return value


EMAIL_PATTERN = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", re.ASCII)


def _email(value: str) -> str:
    value = value.strip().lower()
    if not EMAIL_PATTERN.fullmatch(value) or len(value) > 190:
        raise ValueError("Saisissez une adresse e-mail valide.")
    return value


Phone = Annotated[text(25, 1), AfterValidator(_phone)]
Password = Annotated[str, AfterValidator(_password)]
# Même règle de validation que dans l’application Flutter.
Email = Annotated[str, AfterValidator(_email)]


class PersonalRegisterIn(In):
    first_name: text(80, 1)
    last_name: text(80, 1)
    email: Email
    phone: Phone
    city: text(80, 1)
    gender: Gender
    password: Password


class CompanyFields(In):
    name: text(150, 1)
    legal_name: text(180, 1)
    email: Email
    phone: Phone
    sector: text(80, 1)
    city: text(80, 1)
    address: text(255, 1)
    legal_form: text(60, 1)
    rccm: text(80, 1)
    niu: text(80) = ""
    representative: text(150, 1)
    representative_role: text(100, 1)
    description: text(3000, 1)
    presentation: text(5000) = ""
    missions: text(5000) = ""
    size: text(60) = ""
    website: text(200) = ""
    socials: text(200) = ""


class CompanyRegisterIn(CompanyFields):
    password: Password


class CompanyUpdateIn(In):
    name: text(150, 1) | None = None
    legal_name: text(180, 1) | None = None
    email: Email | None = None
    phone: Phone | None = None
    sector: text(80, 1) | None = None
    city: text(80, 1) | None = None
    address: text(255, 1) | None = None
    legal_form: text(60, 1) | None = None
    rccm: text(80, 1) | None = None
    niu: text(80) | None = None
    representative: text(150, 1) | None = None
    representative_role: text(100, 1) | None = None
    description: text(3000, 1) | None = None
    presentation: text(5000) | None = None
    missions: text(5000) | None = None
    size: text(60) | None = None
    website: text(200) | None = None
    socials: text(200) | None = None


class EntryIO(In):
    title: text(150, 1)
    place: text(150) = ""
    period: text(60) = ""
    details: text(2000) = ""


class UserUpdateIn(In):
    gender: Gender | None = None
    first_name: text(80, 1) | None = None
    last_name: text(80, 1) | None = None
    phone: Phone | None = None
    city: text(80, 1) | None = None
    headline: text(120) | None = None
    bio: text(3000) | None = None
    skills: list[text(80, 1)] | None = Field(None, max_length=50)
    certifications: list[text(150, 1)] | None = Field(None, max_length=50)
    experiences: list[EntryIO] | None = Field(None, max_length=30)
    educations: list[EntryIO] | None = Field(None, max_length=30)
    phone_public: bool | None = None
    email_public: bool | None = None
    profile_searchable: bool | None = None


class LoginIn(In):
    email: str = Field(max_length=190)
    password: str = Field(max_length=128)


class RefreshIn(In):
    refresh_token: str = Field(max_length=200)


class DeleteAccountIn(In):
    password: str = Field(max_length=128)


class PasswordChangeIn(In):
    current_password: str = Field(max_length=128)
    new_password: Password


class PreferencesIn(In):
    preferences: dict[NotificationType, bool]


class FileOut(Out):
    id: Id
    kind: FileKind
    name: str
    size: int
    content_type: str
    url: str
    created_at: datetime


class CompanyOut(Out):
    """Profil public d'une entreprise."""

    id: Id
    owner_id: Id
    name: str
    legal_name: str
    email: str
    phone: str
    sector: str
    city: str
    address: str
    legal_form: str
    description: str
    presentation: str
    missions: str
    size: str
    website: str
    socials: str
    logo_url: str | None
    cover_url: str | None
    verification: VerificationStatus
    is_active: bool
    active_offers: int = 0
    created_at: datetime


class CompanyPrivateOut(CompanyOut):
    """Réservé à l'entreprise elle-même et à l'administrateur."""

    rccm: str
    niu: str
    representative: str
    representative_role: str
    rejection_reason: str
    suspension_reason: str
    documents: list[FileOut]


class UserOut(Out):
    """Profil d'un particulier. Les champs non autorisés valent `null` ou sont vides."""

    id: Id
    role: Role
    first_name: str
    last_name: str
    city: str
    gender: Gender | None = None
    headline: str
    bio: str
    skills: list[str]
    certifications: list[str]
    experiences: list[EntryIO]
    educations: list[EntryIO]
    photo_url: str | None
    verified: bool
    phone: str | None
    email: str | None
    career_visible: bool
    created_at: datetime


class MeOut(Out):
    id: Id
    role: Role
    first_name: str
    last_name: str
    email: str
    phone: str
    city: str
    status: AccountStatus
    gender: Gender | None = None
    headline: str = ""
    bio: str = ""
    skills: list[str] = []
    certifications: list[str] = []
    experiences: list[EntryIO] = []
    educations: list[EntryIO] = []
    photo_url: str | None = None
    cv: FileOut | None = None
    phone_public: bool = False
    email_public: bool = False
    profile_searchable: bool = True
    verified: bool = False
    company: CompanyPrivateOut | None = None
    notification_prefs: dict[NotificationType, bool]
    created_at: datetime


class TokenOut(Out):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class SessionOut(TokenOut):
    user: MeOut


class ResetPasswordIn(In):
    email: Email
    code: text(6, 6)
    password: Password


class DeviceIn(In):
    """Abonnement Web Push fourni par le navigateur."""

    endpoint: text(700, 20)
    p256dh: text(120, 40)
    auth: text(50, 10)

    @field_validator("endpoint")
    @classmethod
    def known_push_service(cls, value: str) -> str:
        # Le serveur contactera cette adresse : seuls les services des navigateurs sont admis.
        url = urlsplit(value)
        host = url.hostname or ""
        if url.scheme != "https" or url.port not in (None, 443) or not host.endswith(PUSH_HOSTS):
            raise ValueError("Service de notification non reconnu.")
        return value


class DeviceRemoveIn(In):
    endpoint: text(700, 20)


class PushKeyOut(Out):
    public_key: str
