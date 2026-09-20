from fastapi import Request, status
from fastapi.responses import JSONResponse
from schemas.common import ErrorDetailResponse


class BaseAPIException(Exception):
    def __init__(self, message: str, status_code: int = status.HTTP_400_BAD_REQUEST, extra: dict = None):
        self.message = message
        self.status_code = status_code
        self.extra = extra or {}
        super().__init__(message)


class SessionNotFoundException(BaseAPIException):
    def __init__(self, session_id: str):
        super().__init__(
            message=f"Session with ID '{session_id}' was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class SessionAlreadyEndedException(BaseAPIException):
    def __init__(self, session_id: str):
        super().__init__(
            message=f"Session '{session_id}' has already been completed/ended.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class InvalidEventPayloadException(BaseAPIException):
    def __init__(self, detail: str):
        super().__init__(
            message=f"Invalid event payload: {detail}",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )


async def custom_api_exception_handler(request: Request, exc: BaseAPIException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorDetailResponse(
            error=exc.__class__.__name__,
            detail=exc.message,
            status_code=exc.status_code,
            extra=exc.extra,
        ).model_dump(),
    )
