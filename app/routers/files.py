from fastapi import APIRouter, File, Form, Response, UploadFile
from fastapi.responses import FileResponse

from app.core.dependencies import DB, CurrentUser, Viewer
from app.models.enums import FileKind
from app.schemas.account import FileOut
from app.services import files

router = APIRouter(prefix="/files", tags=["Fichiers"])


@router.post("", response_model=FileOut, status_code=201,
             summary="Envoyer une photo, un logo, une couverture, un CV ou un justificatif")
def upload(user: CurrentUser, db: DB, kind: FileKind = Form(), file: UploadFile = File()):
    return files.file_out(files.upload(db, user, kind, file))


@router.get("/{file_id}", response_class=FileResponse, summary="Télécharger un fichier (droits vérifiés)")
def download(file_id: int, viewer: Viewer, db: DB):
    file = files.get_for_download(db, viewer, file_id)
    public = file.kind in files.PUBLIC_KINDS
    return FileResponse(
        files.path_of(file), media_type=file.content_type, filename=file.original_name,
        content_disposition_type="inline" if public else "attachment",
        headers={"X-Content-Type-Options": "nosniff",
                 "Cache-Control": "public, max-age=3600" if public else "private, no-store"},
    )


@router.delete("/{file_id}", status_code=204, summary="Retirer un de ses fichiers")
def delete(file_id: int, user: CurrentUser, db: DB):
    files.remove(db, user, file_id)
    return Response(status_code=204)
