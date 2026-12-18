from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

# Every error the API returns has this shape: {"error": {"code": "...", "message": "..."}}
CODES = {400: "BAD_REQUEST", 401: "NOT_AUTHENTICATED", 403: "FORBIDDEN", 404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED", 409: "CONFLICT"}


class ApiError(Exception):
    """Raise this anywhere. It becomes {"error": {"code": ..., "message": ...}}."""

    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message


def _body(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


def api_error_handler(request: Request, exc: ApiError):
    return _body(exc.status, exc.code, exc.message)


def validation_error_handler(request: Request, exc: RequestValidationError):
    first = exc.errors()[0]
    field = ".".join(str(p) for p in first["loc"] if p not in ("body", "query", "path"))
    message = f"{field}: {first['msg']}" if field else first["msg"]
    return _body(422, "VALIDATION_ERROR", message)


def http_error_handler(request: Request, exc: StarletteHTTPException):
    """Covers FastAPI's own errors (404 unknown URL, 405 wrong method, ...)."""
    return _body(exc.status_code, CODES.get(exc.status_code, "HTTP_ERROR"), str(exc.detail))


def unexpected_error_handler(request: Request, exc: Exception):
    """Last resort: never leak a traceback to the client. The traceback still prints in your terminal."""
    return _body(500, "INTERNAL_ERROR", "Something went wrong on the server.")


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, api_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_error_handler)
    app.add_exception_handler(Exception, unexpected_error_handler)