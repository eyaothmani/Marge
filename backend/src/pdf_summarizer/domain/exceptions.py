class DomainError(Exception):
    pass


class DocumentNotFoundError(DomainError, ValueError):
    pass


class InvalidDocumentError(DomainError):
    pass


class InvalidExplanationError(DomainError):
    pass


class UnsupportedActionError(DomainError):
    pass
