"""Base exception class for the service."""


class ServiceError(Exception):
    """Base class for all domain and application exceptions."""

    def __init__(self, message: str, code: str | None = None):
        super().__init__(message)
        self.message = message
        self.code = code or self.__class__.__name__

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}(message={self.message!r}, code={self.code!r})"
        )
