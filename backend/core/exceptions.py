"""Structured API exceptions and FastAPI error handlers."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from agent.interfaces import AgentError


class ErrorResponse(BaseModel):
    """Consistent JSON error payload returned by all API endpoints."""

    error_code: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)
    details: dict[str, Any] = Field(default_factory=dict)


class ApiDomainError(Exception):
    """Base exception for backend service-layer errors."""

    def __init__(
        self,
        *,
        status_code: int,
        error_code: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.status_code = status_code
        self.error_code = error_code
        self.message = message
        self.details = details or {}
        super().__init__(message)


class NotFoundError(ApiDomainError):
    """Raised when a requested resource does not exist."""

    def __init__(self, resource: str, resource_id: str) -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="not_found",
            message=f"{resource} '{resource_id}' was not found.",
            details={"resource": resource, "id": resource_id},
        )


class ConflictError(ApiDomainError):
    """Raised when a resource creation conflicts with existing state."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            error_code="conflict",
            message=message,
            details=details,
        )


class BadRequestError(ApiDomainError):
    """Raised when business-rule validation fails."""

    def __init__(
        self,
        message: str,
        error_code: str = "validation_error",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code=error_code,
            message=message,
            details=details,
        )


def register_exception_handlers(app: FastAPI) -> None:
    """Attach consistent JSON exception handlers to the FastAPI app."""

    @app.exception_handler(ApiDomainError)
    async def handle_domain_error(
        _request: Request, exc: ApiDomainError
    ) -> JSONResponse:
        payload = ErrorResponse(
            error_code=exc.error_code,
            message=exc.message,
            details=exc.details,
        )
        return JSONResponse(status_code=exc.status_code, content=payload.model_dump())

    @app.exception_handler(AgentError)
    async def handle_agent_error(_request: Request, exc: AgentError) -> JSONResponse:
        payload = ErrorResponse(
            error_code=exc.detail.code.value,
            message=exc.detail.message,
            details={
                "agent_name": exc.detail.agent_name.value,
                **dict(exc.detail.details),
            },
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=payload.model_dump(),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        payload = ErrorResponse(
            error_code="request_validation_error",
            message="Request payload validation failed.",
            details={"errors": exc.errors()},
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=payload.model_dump(),
        )

    @app.exception_handler(HTTPException)
    async def handle_http_error(_request: Request, exc: HTTPException) -> JSONResponse:
        payload = ErrorResponse(
            error_code="http_error",
            message=str(exc.detail),
            details={},
        )
        return JSONResponse(status_code=exc.status_code, content=payload.model_dump())
