"""WSGI-точка входа для production-сервера (waitress, gunicorn и т. п.)."""

from app import app

__all__ = ["app"]
