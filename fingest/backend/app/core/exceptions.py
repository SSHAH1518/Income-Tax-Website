"""
core/exceptions.py
-------------------
Centralized exception hierarchy.
All custom exceptions inherit from FingestException.
HTTP status codes are set here, not in routes.
"""

from fastapi import HTTPException
from typing import Optional, Any


class FingestException(Exception):
    """Base exception for all application errors."""
    status_code: int = 500
    detail: str = "An unexpected error occurred."

    def __init__(self, detail: Optional[str] = None, **kwargs: Any):
        self.detail = detail or self.__class__.detail
        super().__init__(self.detail)

    def to_http(self) -> HTTPException:
        return HTTPException(status_code=self.status_code, detail=self.detail)


# ── Auth exceptions ───────────────────────────────────────────────────────────

class AuthenticationError(FingestException):
    status_code = 401
    detail = "Authentication required."


class InvalidCredentialsError(FingestException):
    status_code = 401
    detail = "Invalid email or password."


class TokenExpiredError(FingestException):
    status_code = 401
    detail = "Token has expired."


class InsufficientPermissionsError(FingestException):
    status_code = 403
    detail = "You do not have permission to perform this action."


# ── Resource exceptions ───────────────────────────────────────────────────────

class NotFoundError(FingestException):
    status_code = 404
    detail = "Resource not found."


class DuplicateError(FingestException):
    status_code = 409
    detail = "Resource already exists."


class DuplicateDocumentError(DuplicateError):
    detail = "This document has already been uploaded and processed."


# ── Validation exceptions ─────────────────────────────────────────────────────

class ValidationError(FingestException):
    status_code = 422
    detail = "Validation failed."


class FileValidationError(ValidationError):
    detail = "File validation failed."


class NoTransactionsError(ValidationError):
    detail = "No transactions could be extracted from this file."


# ── Processing exceptions ─────────────────────────────────────────────────────

class ProcessingError(FingestException):
    status_code = 500
    detail = "File processing failed."


class ParseError(ProcessingError):
    detail = "Failed to parse file content."


class AIServiceError(FingestException):
    status_code = 503
    detail = "AI classification service unavailable."


# ── Business logic exceptions ─────────────────────────────────────────────────

class TaxComputationError(FingestException):
    status_code = 500
    detail = "Tax computation failed."


class ReconciliationError(FingestException):
    status_code = 500
    detail = "Reconciliation failed."
