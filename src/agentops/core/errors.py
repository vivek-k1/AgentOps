from typing import Any


class AppError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or []


class NotFound(AppError):
    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__("not_found", message, 404)


class Forbidden(AppError):
    def __init__(self, message: str = "Forbidden", code: str = "forbidden") -> None:
        super().__init__(code, message, 403)


class Unauthenticated(AppError):
    def __init__(self, message: str = "Unauthenticated", code: str = "unauthenticated") -> None:
        super().__init__(code, message, 401)


class Conflict(AppError):
    def __init__(self, message: str, code: str = "conflict") -> None:
        super().__init__(code, message, 409)
