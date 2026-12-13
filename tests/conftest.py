# -*- coding: utf-8 -*-
import os
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DB = ROOT / "db" / "milk_factory.db"


@pytest.fixture(scope="session")
def client(tmp_path_factory):
    """Клиент API на копии БД, чтобы тесты не меняли рабочую базу."""
    db_copy = tmp_path_factory.mktemp("db") / "test.db"
    shutil.copy(SOURCE_DB, db_copy)
    os.environ["MILK_DB_PATH"] = str(db_copy)

    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client
