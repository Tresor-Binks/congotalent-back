"""Point d'entrée : `uvicorn app.main:app`."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic.alias_generators import to_camel
from sqlalchemy import text
from starlette.middleware.gzip import GZipMiddleware
from sqlalchemy.exc import IntegrityError, OperationalError
from starlette.exceptions import HTTPException

from app.core.config import get_settings
from app.core.dependencies import DB
from app.core.errors import ApiError
from app.routers import admin, applications, auth, companies, files, legal, me, posts, sync, users
from app.services import push

logger = logging.getLogger("congotalent")


def error(status: int, code: str, message: str, fields: dict | None = None) -> JSONResponse:
    body = {"code": code, "message": message}
    if fields:
        body["fields"] = fields
    headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
    return JSONResponse({"error": body}, status_code=status, headers=headers)


MESSAGES = {
    "missing": "Ce champ est obligatoire.",
    "string_too_short": "Ce champ est obligatoire.",
    "string_too_long": "Texte trop long.",
    "extra_forbidden": "Champ non autorisé.",
}


def create_app() -> FastAPI:
    settings = get_settings()  # échoue tout de suite si un secret manque
    is_prod = settings.app_env == "production"
    app = FastAPI(
        title="CongoTalent API", version="1.0.0",
        description="API de l'application mobile CongoTalent. Erreurs : "
                    "`{\"error\": {\"code\", \"message\", \"fields\"}}`. Dates en UTC (ISO 8601).",
        docs_url=None if is_prod else "/docs",
        redoc_url=None if is_prod else "/redoc",
        openapi_url="" if is_prod else "/openapi.json",
    )
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    if settings.cors_list:
        app.add_middleware(
            CORSMiddleware, allow_origins=settings.cors_list, allow_methods=["*"],
            allow_headers=["Authorization", "Content-Type"],
        )

    @app.exception_handler(ApiError)
    def api_error(_: Request, e: ApiError):
        fields = {to_camel(k): v for k, v in e.fields.items()} if e.fields else None
        return error(e.status, e.code, e.message, fields)

    @app.exception_handler(RequestValidationError)
    def validation_error(_: Request, e: RequestValidationError):
        fields = {}
        for item in e.errors():
            path = [str(p) for p in item["loc"][1:]] or ["body"]
            message = MESSAGES.get(item["type"]) or item["msg"].removeprefix("Value error, ")
            fields[".".join(path)] = message
        return error(422, "validation_error", "Vérifiez les champs signalés.", fields)

    @app.exception_handler(HTTPException)
    def http_error(_: Request, e: HTTPException):
        code = {404: "not_found", 405: "method_not_allowed"}.get(e.status_code, "http_error")
        return error(e.status_code, code, str(e.detail))

    @app.exception_handler(IntegrityError)
    def integrity_error(_: Request, e: IntegrityError):
        logger.warning("Conflit d'intégrité : %s", e.orig)
        return error(409, "conflict", "Opération en conflit avec une autre. Réessayez.")

    @app.exception_handler(OperationalError)
    def database_error(_: Request, e: OperationalError):
        logger.error("Base de données indisponible : %s", e.orig)
        return error(503, "database_unavailable", "Service momentanément indisponible.")

    for module in (auth, users, companies, files, posts, applications, me, sync, admin):
        app.include_router(module.router, prefix="/api/v1")
    app.include_router(legal.router)
    push.install()

    @app.get("/health", tags=["Supervision"], summary="Serveur et base joignables")
    def health(db: DB):
        db.execute(text("SELECT 1"))
        return {"status": "ok"}

    return app


app = create_app()