# -*- coding: utf-8 -*-
"""Доменные ошибки приложения."""
from typing import Any


class ApiError(Exception):
    """Ошибка, которую API возвращает клиенту в едином формате."""

    def __init__(self, status_code: int, code: str, message: str,
                 details: Any = None):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details


class NotFoundError(ApiError):
    def __init__(self, message: str, details: Any = None):
        super().__init__(404, "NOT_FOUND", message, details)


class ConflictError(ApiError):
    def __init__(self, message: str, details: Any = None):
        super().__init__(409, "CONFLICT", message, details)


class BusinessValidationError(ApiError):
    def __init__(self, message: str, details: Any = None):
        super().__init__(422, "VALIDATION_ERROR", message, details)
