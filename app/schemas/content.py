from datetime import date, datetime
from typing import Literal

from pydantic import Field, model_validator

from app.models.enums import (
    AccountStatus,
    ApplicationStatus,
    ModerationStatus,
    NotificationType,
    PostStatus,
    PostType,
    ReportStatus,
    Role,
    VerificationStatus,
)
from app.schemas.account import FileOut
from app.schemas.base import Id, In, Out, text

Salary = Field(None, gt=0, le=2_000_000_000)


class PostFields(In):
    title: text(150, 1)
    description: text(8000) = ""  # obligatoire sauf brouillon (vérifié par le service)
    sector: text(80, 1)
    city: text(80, 1)
    location: text(150) = ""
    contract: text(60, 1)
    experience: text(60, 1)
    salary_min: int | None = Salary
    salary_max: int | None = Salary
    skills: list[text(80, 1)] = Field([], max_length=30)
    qualifications: text(5000) = ""
    responsibilities: text(5000) = ""
    benefits: text(3000) = ""
    contact: text(2000) = ""
    deadline: date | None = None
    positions: int = Field(1, ge=1, le=10000)
    study_level: text(60) = ""
    background: text(3000) = ""
    education: text(200) = ""
    mobility: text(150) = ""
    availability: text(60) = ""
    cv_file_id: int | None = None


class PostCreateIn(PostFields):
    """`type` = offer (entreprise ou particulier) ou request (particulier)."""

    type: PostType
    draft: bool = False


class PostUpdateIn(PostFields):
    """Remplacement complet, comme le formulaire de modification. `publish` met un brouillon en ligne."""

    publish: bool = False


class PostStatusIn(In):
    status: Literal["active", "closed"]


class CompanyBrief(Out):
    id: Id
    name: str
    verification: VerificationStatus
    logo_url: str | None


class AuthorBrief(Out):
    id: Id
    role: Role
    name: str
    first_name: str
    photo_url: str | None
    verified: bool
    phone: str | None = None


class PostOut(Out):
    id: Id
    type: PostType
    kind: Literal["companyOffer", "personalOffer", "request"]
    author_id: Id
    company_id: Id | None
    employer_name: str
    author_name: str
    author: AuthorBrief
    company: CompanyBrief | None
    title: str
    description: str
    sector: str
    city: str
    location: str
    contract: str
    experience: str
    salary_min: int | None
    salary_max: int | None
    skills: list[str]
    qualifications: str
    responsibilities: str
    benefits: str
    contact: str
    deadline: date | None
    positions: int
    study_level: str
    background: str
    education: str
    mobility: str
    availability: str
    cv: FileOut | None
    views: int
    status: str  # "hidden" si masquée par la modération, sinon publicationStatus
    publication_status: PostStatus
    moderation_status: ModerationStatus
    moderation_reason: str
    likes_count: int
    comments_count: int
    applications_count: int | None  # auteur et administrateur seulement
    liked: bool
    favorite: bool
    applied: bool
    created_at: datetime
    updated_at: datetime


class CommentIn(In):
    text: text(500, 1)


class CommentOut(Out):
    id: Id
    post_id: Id
    author_id: Id
    author_name: str
    author_photo_url: str | None
    text: str
    created_at: datetime


class ReportIn(In):
    reason: text(80, 1)
    details: text(800) = ""


class ApplyIn(In):
    message: text(800) = ""
    cv_file_id: int | None = None


class ApplicationStatusIn(In):
    status: ApplicationStatus
    note: text(500) = ""


class StatusEventOut(Out):
    status: ApplicationStatus
    at: datetime
    note: str


class ApplicantOut(Out):
    id: Id
    name: str
    headline: str
    city: str
    photo_url: str | None
    phone: str
    email: str


class PostRef(Out):
    id: Id
    title: str
    employer_name: str
    author_id: Id
    city: str
    contract: str
    status: str


class ApplicationOut(Out):
    id: Id
    post_id: Id
    applicant_id: Id
    post: PostRef
    applicant: ApplicantOut
    message: str
    cv: FileOut | None
    status: ApplicationStatus
    history: list[StatusEventOut]
    created_at: datetime


class NotificationOut(Out):
    id: Id
    user_id: Id
    role: Role
    type: NotificationType
    category: Literal["application", "offer", "activity", "account"]
    title: str
    body: str
    route: str | None
    actor_id: Id | None
    actor_name: str | None
    actor_photo_url: str | None
    actor_company_id: Id | None
    post_id: Id | None
    status: ApplicationStatus | None
    read: bool
    created_at: datetime


class UnreadOut(Out):
    unread: int


class ReasonIn(In):
    reason: text(500, 1)


class ReferenceIn(In):
    values: list[text(80, 1)] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def unique(self):
        if len({v.casefold() for v in self.values}) != len(self.values):
            raise ValueError("La liste contient des doublons.")
        return self


class ReferenceOut(Out):
    sectors: list[str]
    cities: list[str]
    contracts: list[str]
    experience_levels: list[str]
    availabilities: list[str]
    company_sizes: list[str]
    legal_forms: list[str]
    study_levels: list[str]
    report_reasons: list[str]


class AdminUserOut(Out):
    id: Id
    role: Role
    name: str
    first_name: str
    last_name: str
    email: str
    phone: str
    city: str
    headline: str
    status: AccountStatus
    suspension_reason: str
    company_id: Id | None
    posts_count: int
    applications_count: int
    last_login_at: datetime | None
    created_at: datetime


class ReportOut(Out):
    id: Id
    post_id: Id
    post_title: str
    post_status: str
    reporter_id: Id
    reporter_name: str
    reason: str
    details: str
    status: ReportStatus
    created_at: datetime


class ActivityOut(Out):
    id: Id
    at: datetime
    category: str
    type: str
    user_id: Id | None
    actor_id: Id | None
    description: str


class SeriesPoint(Out):
    label: str
    value: int


class CompanyStatsOut(Out):
    period: str
    offers: dict[str, int]
    applications: dict[str, int]
    applications_over_time: list[SeriesPoint]
    applications_per_offer: list[SeriesPoint]
    views_per_offer: list[SeriesPoint]


class AdminStatsOut(Out):
    period: str
    users: dict[str, int]
    companies: dict[str, int]
    posts: dict[str, int]
    applications: dict[str, int]
    signups_over_time: list[SeriesPoint]
    posts_over_time: list[SeriesPoint]
    applications_over_time: list[SeriesPoint]
    activity_over_time: list[SeriesPoint]
    users_by_city: list[SeriesPoint]
    offers_by_sector: list[SeriesPoint]
