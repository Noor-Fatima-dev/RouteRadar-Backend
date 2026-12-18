from fastapi import FastAPI, Request


class ApiError(Exception):
    """Raise this anywhere. It becomes {"error": {"code": ..., "message": ...}}."""

    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message


def api_error_handler(request: Request, exc: ApiError):
    """Return JSONResponse(status=exc.status, content={"error": {"code", "message"}})."""
    pass


def validation_error_handler(request: Request, exc):
    """Turn FastAPI validation errors (422) into the same error shape, code=VALIDATION_ERROR."""
    pass


def register_error_handlers(app: FastAPI) -> None:
    """Hook the handlers above into the app (app.add_exception_handler)."""
    pass
