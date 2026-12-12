class DomainError(Exception):
    """A validation or workflow error safe to display to a user."""


class ConflictError(DomainError):
    """A request conflicts with current persisted state."""


class AuthorizationError(DomainError):
    """An authenticated user is not allowed to perform an operation."""
