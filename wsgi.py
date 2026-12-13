"""WSGI-точка входа.

Загружает именно app.py из корня проекта, даже если в репозитории рядом
лежит пакет app/ от другого проекта.
"""

import importlib.util
from pathlib import Path

_path = Path(__file__).with_name("app.py")
_spec = importlib.util.spec_from_file_location("resonance_app", _path)
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)

app = _module.app

__all__ = ["app"]
