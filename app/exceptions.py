"""Доменные ошибки сервисного слоя.

HTTP-слой (app.main) централизованно отображает их в статусы 404/409/422,
поэтому сервисы и репозитории не зависят от FastAPI.
"""


class DomainError(Exception):
    pass


class NotFoundError(DomainError):
    pass


class ConflictError(DomainError):
    pass


class BusinessRuleError(DomainError):
    pass
