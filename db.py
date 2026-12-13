"""Работа с встроенной базой данных SQLite."""

import os
import sqlite3

from flask import current_app, g


def get_db():
    """Открывает соединение с БД на время текущего запроса."""
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"],
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
        g.db.execute("PRAGMA journal_mode = WAL")
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Создаёт схему при первом запуске и наполняет каталог демо-данными."""
    db = get_db()
    schema_path = os.path.join(current_app.root_path, "schema.sql")
    with open(schema_path, encoding="utf-8") as f:
        db.executescript(f.read())
    db.commit()

    # Мягкая миграция для баз, созданных до появления загрузки аватара.
    user_columns = {row["name"] for row in db.execute("PRAGMA table_info(users)")}
    if "avatar_file" not in user_columns:
        db.execute("ALTER TABLE users ADD COLUMN avatar_file TEXT NOT NULL DEFAULT ''")
    album_columns = {row["name"] for row in db.execute("PRAGMA table_info(albums)")}
    if "cover_file" not in album_columns:
        db.execute("ALTER TABLE albums ADD COLUMN cover_file TEXT NOT NULL DEFAULT ''")
    track_columns = {row["name"] for row in db.execute("PRAGMA table_info(tracks)")}
    if "feat" not in track_columns:
        db.execute("ALTER TABLE tracks ADD COLUMN feat TEXT NOT NULL DEFAULT ''")
    if "source_url" not in track_columns:
        db.execute("ALTER TABLE tracks ADD COLUMN source_url TEXT NOT NULL DEFAULT ''")
    if "source_name" not in track_columns:
        db.execute("ALTER TABLE tracks ADD COLUMN source_name TEXT NOT NULL DEFAULT ''")
    artist_columns = {row["name"] for row in db.execute("PRAGMA table_info(artists)")}
    if "photo_file" not in artist_columns:
        db.execute("ALTER TABLE artists ADD COLUMN photo_file TEXT NOT NULL DEFAULT ''")
    db.commit()

    empty = db.execute("SELECT COUNT(*) AS c FROM albums").fetchone()["c"] == 0
    if empty:
        from seed import seed_database

        seed_database(db)
        db.commit()

    # Реальные рэп-релизы добавляются и в существующую базу, без потери данных.
    from rap_catalog import ensure_rap_catalog

    ensure_rap_catalog(db)
    db.commit()
