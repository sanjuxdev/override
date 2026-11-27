from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class DomainError(Exception):
    """Base exception for domain errors mapped to the standard API error envelope."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or {}


def error_response(
    status_code: int,
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details or {},
            }
        },
    )


async def domain_error_handler(_request: Request, exc: DomainError) -> JSONResponse:
    return error_response(exc.status_code, exc.code, exc.message, exc.details)


async def validation_error_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    return error_response(
        400,
        "validation_error",
        "Request validation failed.",
        {"errors": exc.errors()},
    )


async def unhandled_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    return error_response(
        500,
        "internal_error",
        "An unexpected error occurred.",
    )
