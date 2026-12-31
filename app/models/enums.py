"""Les noms correspondent aux énumérations Dart. Cinq statuts indépendants :
compte (AccountStatus), vérification (VerificationStatus), publication (PostStatus),
candidature (ApplicationStatus) et modération (ModerationStatus)."""

from enum import StrEnum


class Role(StrEnum):
    personal = "personal"
    company = "company"
    admin = "admin"


class AccountStatus(StrEnum):
    active = "active"
    suspended = "suspended"


class VerificationStatus(StrEnum):
    unverified = "unverified"
    verified = "verified"
    rejected = "rejected"


class PostType(StrEnum):
    offer = "offer"
    request = "request"


class PostStatus(StrEnum):
    draft = "draft"
    active = "active"
    closed = "closed"


class ModerationStatus(StrEnum):
    visible = "visible"
    hidden = "hidden"


class ApplicationStatus(StrEnum):
    pending = "pending"
    review = "review"
    interview = "interview"
    rejected = "rejected"
    accepted = "accepted"


class NotificationType(StrEnum):
    application = "application"
    status = "status"
    interaction = "interaction"
    comment = "comment"
    info = "info"
    offer = "offer"
    verification = "verification"
    moderation = "moderation"
    admin = "admin"


class ReportStatus(StrEnum):
    open = "open"
    dismissed = "dismissed"


class FileKind(StrEnum):
    photo = "photo"
    logo = "logo"
    cover = "cover"
    cv = "cv"
    attachment = "attachment"
    document = "document"
    verification = "verification"


class ReferenceKind(StrEnum):
    sector = "sector"
    city = "city"
    contract = "contract"


class Gender(StrEnum):
    male = "male"
    female = "female"
