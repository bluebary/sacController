from fastapi import HTTPException, status


class SACException(Exception):
    pass


class SessionNotFoundError(SACException):
    pass


class ProxyConnectionError(SACException):
    pass


class RedisNotInitializedError(SACException):
    pass


def not_found_error(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


def internal_error(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)
