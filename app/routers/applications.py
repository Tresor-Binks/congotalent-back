from fastapi import APIRouter, Depends
from sqlalchemy import select

from app.core.dependencies import DB, CurrentUser, Member, Personal
from app.core.errors import forbidden
from app.models import Application, Post
from app.models.enums import ApplicationStatus
from app.schemas.base import Page
from app.schemas.content import ApplicationOut, ApplicationStatusIn, ApplyIn
from app.services import applications, posts
from app.utils.pagination import Paging, paginate

router = APIRouter(tags=["Candidatures"])


def _page(db, query, paging, status):
    if status:
        query = query.where(Application.status == status)
    query = query.order_by(Application.created_at.desc(), Application.id.desc())
    return paginate(db, query, paging, lambda rows: [applications.serialize(a) for a in rows])


@router.post("/posts/{post_id}/applications", response_model=ApplicationOut, status_code=201,
             summary="Postuler (transmis immédiatement au recruteur)")
def apply(post_id: int, data: ApplyIn, user: Personal, db: DB):
    return applications.serialize(applications.apply(db, user, post_id, data.message, data.cv_file_id))


@router.get("/applications/mine", response_model=Page[ApplicationOut], summary="Mes candidatures")
def mine(user: Personal, db: DB, status: ApplicationStatus | None = None, paging: Paging = Depends()):
    return _page(db, select(Application).where(Application.applicant_id == user.id), paging, status)


@router.get("/applications/received", response_model=Page[ApplicationOut],
            summary="Candidatures reçues sur mes offres (entreprise ou particulier)")
def received(user: Member, db: DB, status: ApplicationStatus | None = None, postId: int | None = None,
             paging: Paging = Depends()):
    query = select(Application).join(Post, Post.id == Application.post_id).where(Post.author_id == user.id)
    if postId is not None:
        if posts.get_visible(db, postId, user).author_id != user.id:
            raise forbidden("Ces candidatures ne vous sont pas destinées.", "not_owner")
        query = query.where(Application.post_id == postId)
    return _page(db, query, paging, status)


@router.get("/applications/{application_id}", response_model=ApplicationOut, summary="Détail")
def detail(application_id: int, user: CurrentUser, db: DB):
    return applications.serialize(applications.get_for(db, user, application_id))


@router.patch("/applications/{application_id}/status", response_model=ApplicationOut,
              summary="Traiter une candidature reçue")
def set_status(application_id: int, data: ApplicationStatusIn, user: Member, db: DB):
    return applications.serialize(
        applications.set_status(db, user, application_id, data.status, data.note))
