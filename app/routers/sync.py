from fastapi import APIRouter
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from app.core.dependencies import DB, Viewer
from app.services import sync

router = APIRouter(tags=["Application mobile"])


@router.get("/sync", summary="Données visibles par le compte, au format de l'application Flutter")
def snapshot(viewer: Viewer, db: DB):
    data = jsonable_encoder(sync.snapshot(db, viewer))
    return JSONResponse(data, headers={"Cache-Control": "private, no-store"})
