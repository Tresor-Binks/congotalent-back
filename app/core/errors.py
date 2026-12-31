"""Erreurs métier renvoyées sous la forme {"error": {"code", "message", "fields"}}."""


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, fields: dict | None = None):
        super().__init__(message)
        self.status, self.code, self.message, self.fields = status, code, message, fields


def bad_request(message: str, code: str = "invalid_request") -> ApiError:
    return ApiError(400, code, message)


def unauthorized(message: str = "Connectez-vous pour continuer.", code: str = "not_authenticated") -> ApiError:
    return ApiError(401, code, message)


def forbidden(message: str = "Vous n'êtes pas autorisé à faire cela.", code: str = "forbidden") -> ApiError:
    return ApiError(403, code, message)


def not_found(message: str = "Élément introuvable.") -> ApiError:
    return ApiError(404, "not_found", message)


def conflict(message: str, code: str = "conflict") -> ApiError:
    return ApiError(409, code, message)


def invalid(field: str, message: str) -> ApiError:
    return ApiError(422, "validation_error", message, {field: message})
