"""Sanitize validation errors for public authentication routes."""

from fastapi import Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response

_AUTH_ROUTES = {"/registro", "/login"}
_AUTH_FIELDS = {"email", "password", "rol"}
_MESSAGES = {
    "missing": "Field required",
    "string_type": "Input should be a valid string",
    "string_too_short": "String is too short",
    "string_too_long": "String is too long",
    "literal_error": "Input should be an allowed value",
    "extra_forbidden": "Extra inputs are not permitted",
    "value_error": "Invalid value",
    "json_invalid": "Invalid JSON",
    "model_attributes_type": "Input should be a valid object",
    "model_type": "Input should be a valid object",
}


async def handle_request_validation_error(
    request: Request, exc: RequestValidationError
) -> Response:
    """Return only safe validation metadata for authentication requests."""
    route = request.scope.get("route")
    if request.method != "POST" or getattr(route, "path", None) not in _AUTH_ROUTES:
        return await request_validation_exception_handler(request, exc)

    details = []
    for error in exc.errors():
        loc = error.get("loc", ())
        # Unknown field names can themselves contain secrets (extra fields).
        safe_loc = ["body"]
        if len(loc) >= 2 and loc[0] == "body" and loc[1] in _AUTH_FIELDS:
            safe_loc.append(loc[1])
        error_type = error.get("type")
        if error_type not in _MESSAGES:
            error_type = "validation_error"
        details.append(
            {
                "type": error_type,
                "loc": safe_loc,
                "msg": _MESSAGES.get(error_type, "Invalid value"),
            }
        )
    return JSONResponse(status_code=422, content={"detail": details})
