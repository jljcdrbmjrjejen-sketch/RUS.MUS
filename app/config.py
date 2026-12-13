# -*- coding: utf-8 -*-
"""Конфигурация приложения."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]


class Settings:
    app_name = "ИС «Молочный комбинат»"
    api_prefix = "/api/v1"
    version = "1.0.0"

    db_path = Path(os.environ.get("MILK_DB_PATH", BASE_DIR / "db" / "milk_factory.db"))
    queries_dir = BASE_DIR / "db" / "queries"

    default_page_size = 20
    max_page_size = 100


settings = Settings()
