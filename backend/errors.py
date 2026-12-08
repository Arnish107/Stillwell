"""Application errors. Messages are written for the person using the app."""
from __future__ import annotations


class ScreeningError(Exception):
    """A problem the user can understand and act on. Never carries a stack trace to the client."""

    def __init__(self, code: str, message: str, status: int = 422):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


class ServiceUnavailable(ScreeningError):
    def __init__(self, code: str, message: str):
        super().__init__(code, message, status=503)
