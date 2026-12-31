from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import select

from app.core.dependencies import DB, CurrentUser, Member, Personal, Viewer
from app.core.errors import forbidden, not_found
from app.models import Comment, Post
from app.models.enums import ModerationStatus, PostStatus, PostType
from app.schemas.base import Page
from app.schemas.content import (
    CommentIn,
    CommentOut,
    PostCreateIn,
    PostOut,
    PostStatusIn,
    PostUpdateIn,
    ReportIn,
)
from app.services import posts
from app.utils.pagination import Paging, paginate

router = APIRouter(tags=["Publications"])


def filters(
    q: str | None = Query(None, max_length=100, description="Tous les mots doivent être présents"),
    type: PostType | None = None,
    kind: Literal["companyOffer", "personalOffer", "request"] | None = None,
    sector: str | None = None,
    city: str | None = None,
    location: str | None = Query(None, max_length=100),
    contract: str | None = None,
    experience: str | None = None,
    salary_min: int | None = Query(None, ge=0, alias="salaryMin"),
    salary_max: int | None = Query(None, ge=0, alias="salaryMax"),
    max_age_days: int | None = Query(None, ge=1, le=3650, alias="maxAgeDays"),
    company_id: int | None = Query(None, alias="companyId"),
    author_id: int | None = Query(None, alias="authorId"),
    sort: Literal["recent", "popular"] = "recent",
) -> dict:
    return locals()


def _one(db, post, viewer):
    return posts.serialize(db, [post], viewer)[0]


@router.get("/posts", response_model=Page[PostOut], summary="Fil public : recherche et filtres")
def feed(viewer: Viewer, db: DB, f: dict = Depends(filters), paging: Paging = Depends()):
    query = posts.search(posts.base_query().where(posts.public_clause()), **f)
    return paginate(db, query, paging, lambda rows: posts.serialize(db, rows, viewer))


@router.get("/posts/mine", response_model=Page[PostOut], summary="Mes publications, tous statuts")
def mine(user: Member, db: DB, status: Literal["draft", "active", "closed", "hidden"] | None = None,
         paging: Paging = Depends()):
    query = posts.base_query().where(Post.author_id == user.id)
    if status == "hidden":
        query = query.where(Post.moderation_status == ModerationStatus.hidden)
    elif status:
        query = query.where(Post.status == PostStatus(status),
                            Post.moderation_status == ModerationStatus.visible)
    query = query.order_by(Post.created_at.desc(), Post.id.desc())
    return paginate(db, query, paging, lambda rows: posts.serialize(db, rows, user))


@router.post("/posts", response_model=PostOut, status_code=201,
             summary="Publier une offre ou une demande (visible immédiatement)")
def create(data: PostCreateIn, user: Member, db: DB):
    return _one(db, posts.create(db, user, data), user)


@router.get("/posts/{post_id}", response_model=PostOut, summary="Détail d'une publication")
def detail(post_id: int, viewer: Viewer, db: DB):
    return _one(db, posts.get_visible(db, post_id, viewer), viewer)


@router.put("/posts/{post_id}", response_model=PostOut, summary="Modifier sa publication")
def update(post_id: int, data: PostUpdateIn, user: Member, db: DB):
    return _one(db, posts.update(db, user, post_id, data), user)


@router.patch("/posts/{post_id}/status", response_model=PostOut, summary="Clôturer ou remettre en ligne")
def set_status(post_id: int, data: PostStatusIn, user: Member, db: DB):
    return _one(db, posts.set_status(db, user, post_id, data.status), user)


@router.delete("/posts/{post_id}", status_code=204, summary="Supprimer sa publication")
def delete(post_id: int, user: Member, db: DB):
    posts.delete(db, user, post_id)
    return Response(status_code=204)


@router.post("/posts/{post_id}/view", status_code=204, summary="Compter une consultation")
def view(post_id: int, viewer: Viewer, db: DB):
    posts.add_view(db, posts.get_visible(db, post_id, viewer), viewer)
    return Response(status_code=204)


@router.put("/posts/{post_id}/like", response_model=PostOut, summary="Aimer")
def like(post_id: int, user: Member, db: DB):
    posts.like_post(db, user, post_id, True)
    return _one(db, posts.get(db, post_id), user)


@router.delete("/posts/{post_id}/like", response_model=PostOut, summary="Ne plus aimer")
def unlike(post_id: int, user: Member, db: DB):
    posts.like_post(db, user, post_id, False)
    return _one(db, posts.get_visible(db, post_id, user), user)


@router.put("/posts/{post_id}/favorite", status_code=204, summary="Ajouter aux favoris (particuliers)")
def favorite(post_id: int, user: Personal, db: DB):
    posts.set_favorite(db, user, post_id, True)
    return Response(status_code=204)


@router.delete("/posts/{post_id}/favorite", status_code=204, summary="Retirer des favoris")
def unfavorite(post_id: int, user: Personal, db: DB):
    posts.set_favorite(db, user, post_id, False)
    return Response(status_code=204)


@router.post("/posts/{post_id}/reports", status_code=201, summary="Signaler une publication")
def report(post_id: int, data: ReportIn, user: Member, db: DB):
    posts.report(db, user, post_id, data.reason, data.details)
    return {"reported": True}


@router.get("/posts/{post_id}/comments", response_model=Page[CommentOut], summary="Commentaires")
def comments(post_id: int, viewer: Viewer, db: DB, paging: Paging = Depends()):
    posts.get_visible(db, post_id, viewer)
    query = select(Comment).where(Comment.post_id == post_id).order_by(Comment.created_at, Comment.id)
    return paginate(db, query, paging, lambda rows: [posts.comment_out(c) for c in rows])


@router.post("/posts/{post_id}/comments", response_model=CommentOut, status_code=201, summary="Commenter")
def comment(post_id: int, data: CommentIn, user: Member, db: DB):
    return posts.comment_out(posts.add_comment(db, user, post_id, data.text))


@router.delete("/comments/{comment_id}", status_code=204, summary="Supprimer un commentaire")
def delete_comment(comment_id: int, user: CurrentUser, db: DB):
    row = db.get(Comment, comment_id)
    if row is None:
        raise not_found("Commentaire introuvable.")
    # L'auteur, ou l'administrateur au titre de la modération.
    if row.author_id != user.id and not user.is_admin:
        raise forbidden()
    db.delete(row)
    db.commit()
    return Response(status_code=204)
