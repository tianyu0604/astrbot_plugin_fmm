class DomainError(ValueError):
    """A business rule rejected the request."""


class Unauthorized(DomainError):
    """The request has no valid session."""
