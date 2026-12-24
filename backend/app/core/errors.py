"""One error format for the whole API.

Every error response looks like this:

    {
      "error": {
        "code": "not_found",              # stable, for the frontend to switch on
        "message": "Bill not found.",     # human readable, safe to show
        "details": [],                    # optional: per-field problems
        "request_id": "3f2c..."           # quote this when reporting a bug
      }
    }

In module code, raise one of the AppError subclasses below. Never return error
dicts by hand, and never let internal details (SQL, stack traces) reach the client.
"""

import logging
from collections.abc import Mapping
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.request_id import REQUEST_ID_HEADER, get_request_id

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Base class for errors we raise on purpose."""

    status_code = 400
    code = "bad_request"
    message = "The request could not be processed."

    def __init__(
        self,
        message: str | None = None,
        *,
        code: str | None = None,
        details: list[dict[str, Any]] | None = None,
    ) -> None:
        self.message = message or self.message
        self.code = code or self.code
        self.details = details or []
        super().__init__(self.message)


class NotAuthenticatedError(AppError):
    status_code = 401
    code = "not_authenticated"
    message = "Please sign in."


class PermissionDeniedError(AppError):
    status_code = 403
    code = "permission_denied"
    message = "You do not have permission to do this."


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"
    message = "Not found."


class ConflictError(AppError):
    status_code = 409
    code = "conflict"
    message = "This conflicts with existing data."


class BusinessRuleError(AppError):
    """The request is well-formed but breaks a business rule (e.g. bill already paid)."""

    status_code = 422
    code = "business_rule"
    message = "This action is not allowed."


# Default codes for errors raised by FastAPI/Starlette themselves (unknown URL, wrong method…)
_HTTP_STATUS_CODES = {
    400: "bad_request",
    401: "not_authenticated",
    403: "permission_denied",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    413: "payload_too_large",
    429: "rate_limited",
}


def _error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    details: list[dict[str, Any]] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    request_id = get_request_id(request)
    body = {
        "error": {
            "code": code,
            "message": message,
            "details": details or [],
            "request_id": request_id,
        }
    }
    all_headers = {**(headers or {}), REQUEST_ID_HEADER: request_id}
    return JSONResponse(status_code=status_code, content=body, headers=all_headers)


async def _app_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)
    return _error_response(request, exc.status_code, exc.code, exc.message, exc.details)


async def _validation_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    details = []
    for err in exc.errors():
        location, *path = err["loc"]
        details.append(
            {
                "location": str(location),  # body, query, path, header
                "field": ".".join(str(p) for p in path),
                "message": err["msg"],
                "type": err["type"],
                # err["input"] is left out on purpose: it may contain a password or PIN
            }
        )
    return _error_response(
        request, 422, "validation_error", "Some fields are missing or invalid.", details
    )


async def _http_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    code = _HTTP_STATUS_CODES.get(exc.status_code, "http_error")
    message = exc.detail if isinstance(exc.detail, str) else "Request failed."
    return _error_response(request, exc.status_code, code, message, headers=exc.headers)


async def _unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    # Full details go to our logs only; the client gets a generic message.
    logger.exception("Unhandled error (request_id=%s)", get_request_id(request))
    return _error_response(
        request, 500, "internal_error", "Something went wrong. Please try again."
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _app_error_handler)
    app.add_exception_handler(RequestValidationError, _validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, _http_error_handler)
    app.add_exception_handler(Exception, _unhandled_error_handler)
