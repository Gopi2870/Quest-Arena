from typing import Any

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class QuestArenaError(Exception):
    """Base domain exception for QuestArena API errors."""

    status_code: int = status.HTTP_400_BAD_REQUEST
    error_code: str = "QUESTARENA_ERROR"

    def __init__(
        self,
        message: str,
        *,
        error_code: str | None = None,
        status_code: int | None = None,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if error_code is not None:
            self.error_code = error_code
        if status_code is not None:
            self.status_code = status_code
        self.details = details


class NotFoundError(QuestArenaError):
    status_code = status.HTTP_404_NOT_FOUND
    error_code = "RESOURCE_NOT_FOUND"


class ConflictError(QuestArenaError):
    status_code = status.HTTP_409_CONFLICT
    error_code = "RESOURCE_CONFLICT"


class ForbiddenError(QuestArenaError):
    status_code = status.HTTP_403_FORBIDDEN
    error_code = "FORBIDDEN"


class ValidationDomainError(QuestArenaError):
    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    error_code = "DOMAIN_VALIDATION_ERROR"


class RateLimitExceededError(QuestArenaError):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    error_code = "RATE_LIMIT_EXCEEDED"


class ExternalServiceError(QuestArenaError):
    status_code = status.HTTP_502_BAD_GATEWAY
    error_code = "EXTERNAL_SERVICE_UNAVAILABLE"


def _request_id(request: Request) -> str | None:
    return getattr(request.state, "request_id", None)


def register_exception_handlers(app: FastAPI) -> None:
    """Register structured JSON exception handlers while preserving FastAPI `detail`."""

    @app.exception_handler(QuestArenaError)
    async def handle_domain_error(request: Request, exc: QuestArenaError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "detail": exc.message,
                "error": {
                    "code": exc.error_code,
                    "message": exc.message,
                    "request_id": _request_id(request),
                    "details": exc.details,
                },
            },
        )

    @app.exception_handler(HTTPException)
    async def handle_http_exception(request: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            headers=exc.headers,
            content={
                "detail": exc.detail,
                "error": {
                    "code": f"HTTP_{exc.status_code}",
                    "message": str(exc.detail),
                    "request_id": _request_id(request),
                    "details": None,
                },
            },
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [
            {
                "loc": [str(part) for part in err.get("loc", [])],
                "msg": err.get("msg", "Invalid value"),
                "type": err.get("type", "validation_error"),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={
                "detail": "Request validation failed",
                "error": {
                    "code": "REQUEST_VALIDATION_ERROR",
                    "message": "Request validation failed",
                    "request_id": _request_id(request),
                    "details": errors,
                },
            },
        )
