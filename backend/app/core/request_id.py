"""Give every request an ID, so one request can be traced through logs and errors.

If the client (or our reverse proxy) sends a safe X-Request-ID, we keep it;
otherwise we make a new one. The ID is returned in the X-Request-ID response header
and in every error body.
"""

import re
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response

REQUEST_ID_HEADER = "X-Request-ID"

# Only accept short, plain IDs from outside, so nobody can inject junk into our logs
_SAFE_ID = re.compile(r"^[A-Za-z0-9-]{8,64}$")


def get_request_id(request: Request) -> str:
    request_id: str | None = getattr(request.state, "request_id", None)
    return request_id or "unknown"


async def request_id_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    incoming = request.headers.get(REQUEST_ID_HEADER, "")
    request.state.request_id = incoming if _SAFE_ID.match(incoming) else uuid.uuid4().hex
    response = await call_next(request)
    response.headers[REQUEST_ID_HEADER] = request.state.request_id
    return response
