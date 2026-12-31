from fastapi import Query
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session


class Paging:
    def __init__(
        self,
        page: int = Query(1, ge=1, le=100_000),
        page_size: int = Query(20, ge=1, le=100, alias="pageSize"),
    ):
        self.page, self.size = page, page_size


def paginate(db: Session, query: Select, paging: Paging, convert) -> dict:
    """`convert` reçoit la liste des objets de la page et renvoie les schémas de sortie."""
    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery())) or 0
    rows = db.scalars(query.limit(paging.size).offset((paging.page - 1) * paging.size)).unique().all()
    return {
        "items": convert(list(rows)),
        "page": paging.page,
        "page_size": paging.size,
        "total": total,
        "pages": (total + paging.size - 1) // paging.size,
    }
