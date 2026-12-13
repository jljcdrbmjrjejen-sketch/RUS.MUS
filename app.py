"""«Резонанс» — сайт оценки музыкальных релизов.

Flask + встроенная база данных SQLite.
Запуск:  python app.py
"""

import os
import re
import secrets
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from functools import wraps

from flask import (
    Flask, Response, abort, flash, g, redirect, render_template, request, send_file,
    send_from_directory, session, url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

import music_search
from audio import generate_preview
from db import close_db, get_db, init_db


def _load_env_file():
    """Читает простые KEY=VALUE из .env, не перезаписывая окружение."""
    path = os.path.join(os.path.dirname(__file__), ".env")
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env_file()

app = Flask(__name__)
PRODUCTION = os.environ.get("RESONANCE_ENV") == "production"
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
    DATABASE=os.environ.get("DATABASE_PATH") or os.path.join(app.root_path, "resonance.db"),
    MAX_CONTENT_LENGTH=64 * 1024 * 1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=PRODUCTION,
    PREFERRED_URL_SCHEME="https" if PRODUCTION else "http",
)

if PRODUCTION:
    if not os.environ.get("SECRET_KEY"):
        raise RuntimeError("В production обязательно задайте SECRET_KEY.")
    from werkzeug.middleware.proxy_fix import ProxyFix

    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

trusted_hosts = [host.strip() for host in os.environ.get("TRUSTED_HOSTS", "").split(",") if host.strip()]
if trusted_hosts:
    app.config["TRUSTED_HOSTS"] = trusted_hosts

MEDIA_AUDIO = os.environ.get("AUDIO_DIR") or os.path.join(app.root_path, "media", "audio")
MEDIA_ROOT = os.environ.get("MEDIA_ROOT") or os.path.join(app.root_path, "static")


def find_track_audio(track_id):
    """Ищет MP3 в каталоге аудио, а затем в корне проекта (для GitHub-деплоя)."""
    for folder in (MEDIA_AUDIO, app.root_path):
        path = os.path.join(folder, f"track_{track_id}.mp3")
        if os.path.isfile(path):
            return path
    return None

app.teardown_appcontext(close_db)


@app.route("/media/<path:filename>")
def media_file(filename):
    """Отдаёт загруженные обложки, аватарки и аудио из постоянного хранилища."""
    return send_from_directory(MEDIA_ROOT, filename, max_age=86400)

AVATARS = {"gold", "crimson", "emerald", "azure", "violet", "copper"}
ITEM_TYPES = {"album", "track"}


# --------------------------------------------------------------------------
# Инициализация базы
# --------------------------------------------------------------------------
with app.app_context():
    init_db()


# --------------------------------------------------------------------------
# CSRF-защита и текущий пользователь
# --------------------------------------------------------------------------
def csrf_token() -> str:
    token = session.get("_csrf")
    if not token:
        token = secrets.token_hex(16)
        session["_csrf"] = token
    return token


@app.before_request
def canonical_host():
    """www.rezonansmusic.ru -> rezonansmusic.ru (на случай, если прокси не редиректит)."""
    if not PRODUCTION:
        return None
    host = request.host.split(":")[0].lower()
    if host == "www.rezonansmusic.ru":
        return redirect("https://rezonansmusic.ru" + request.full_path.rstrip("?"), code=301)
    return None


@app.after_request
def security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; img-src 'self' data: https:; media-src 'self' https:; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; script-src 'self'; "
        "connect-src 'self'; form-action 'self'; base-uri 'self'; object-src 'none'; "
        "frame-ancestors 'self'",
    )
    if PRODUCTION and request.is_secure:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


@app.before_request
def protect_csrf():
    if request.method == "POST":
        token = session.get("_csrf", "")
        sent = request.form.get("csrf_token", "")
        if not token or not secrets.compare_digest(token, sent):
            abort(400, description="Недействительный CSRF-токен. Обновите страницу и попробуйте снова.")


@app.before_request
def load_logged_in_user():
    g.user = None
    user_id = session.get("user_id")
    if user_id is not None:
        g.user = get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if g.user is None:
            session.clear()


@app.context_processor
def inject_globals():
    unread = 0
    if g.get("user"):
        unread = get_db().execute(
            "SELECT COUNT(*) AS c FROM notifications WHERE user_id = ? AND is_read = 0",
            (g.user["id"],),
        ).fetchone()["c"]
    return {
        "current_user": g.get("user"),
        "csrf_token": csrf_token,
        "unread_count": unread,
        "current_year": datetime.now().year,
        "public_base_url": os.environ.get("PUBLIC_BASE_URL", "").rstrip("/"),
    }


# --------------------------------------------------------------------------
# Фильтры и мини-хелперы для шаблонов
# --------------------------------------------------------------------------
RU_MONTHS = ["янв.", "февр.", "мар.", "апр.", "мая", "июн.",
             "июл.", "авг.", "сент.", "окт.", "нояб.", "дек."]


@app.template_filter("human_date")
def human_date(value):
    if not value:
        return ""
    try:
        moment = datetime.strptime(str(value), "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        return str(value)
    now = datetime.now(timezone.utc)
    delta = now - moment
    seconds = delta.total_seconds()
    if seconds < 60:
        return "только что"
    if seconds < 3600:
        return f"{int(seconds // 60)} мин. назад"
    if moment.date() == now.date():
        return f"сегодня в {moment:%H:%M}"
    if (now.date() - moment.date()).days == 1:
        return f"вчера в {moment:%H:%M}"
    if 1 < delta.days < 7:
        return f"{delta.days} дн. назад"
    return f"{moment.day} {RU_MONTHS[moment.month - 1]} {moment.year}"


@app.template_filter("duration")
def duration(seconds):
    try:
        seconds = int(seconds)
    except (TypeError, ValueError):
        return ""
    return f"{seconds // 60}:{seconds % 60:02d}"


@app.template_filter("initials")
def initials(name):
    parts = [p for p in str(name).replace("_", " ").split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[1][0]).upper()


@app.template_global()
def media_url(path):
    return url_for("media_file", filename=path) if path else ""


@app.template_global()
def plural(n, one, few, many):
    n = abs(int(n)) % 100
    if 11 <= n <= 14:
        return many
    n %= 10
    if n == 1:
        return one
    if 2 <= n <= 4:
        return few
    return many


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Сначала войдите в аккаунт.", "info")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def back(default="/"):
    """Безопасный возврат на предыдущую страницу."""
    target = request.form.get("next") or default
    if not target.startswith("/") or target.startswith("//"):
        target = default
    return redirect(target)


def notify(user_id, text, link=""):
    if not user_id:
        return
    get_db().execute(
        "INSERT INTO notifications (user_id, text, link) VALUES (?, ?, ?)",
        (user_id, text, link),
    )


def record_view(item_type, item_id):
    if g.user is None:
        return
    db = get_db()
    db.execute(
        """INSERT INTO view_history (user_id, item_type, item_id) VALUES (?, ?, ?)
           ON CONFLICT (user_id, item_type, item_id)
           DO UPDATE SET viewed_at = datetime('now')""",
        (g.user["id"], item_type, item_id),
    )
    db.commit()


def recent_history(user_id, limit=20):
    rows = get_db().execute(
        """SELECT item_type, item_id, viewed_at FROM view_history
            WHERE user_id = ? ORDER BY viewed_at DESC LIMIT ?""",
        (user_id, limit),
    ).fetchall()
    items = []
    for row in rows:
        item = get_item(row["item_type"], row["item_id"])
        if item:
            item["viewed_at"] = row["viewed_at"]
            items.append(item)
    return items


def item_from_row(item_type, row):
    if row is None:
        return None
    data = dict(row)
    if item_type == "album":
        return {
            "type": "album", "id": data["id"], "title": data["title"],
            "artist_name": data["artist_name"], "artist_id": data.get("artist_id"),
            "year": data.get("year"), "genre": data.get("genre"),
            "cover": data.get("cover", "noir"), "cover_file": data.get("cover_file", ""),
            "url": f"/album/{data['id']}",
            "avg_score": data.get("avg_score"), "rating_count": data.get("rating_count", 0),
        }
    return {
        "type": "track", "id": data["id"], "title": data["title"],
        "feat": data.get("feat", ""),
        "source_url": data.get("source_url", ""), "source_name": data.get("source_name", ""),
        "artist_name": data["artist_name"], "artist_id": data.get("artist_id"),
        "album_id": data.get("album_id"), "album_title": data.get("album_title"),
        "year": data.get("year"), "genre": data.get("genre"),
        "cover": data.get("cover", "noir"), "cover_file": data.get("cover_file", ""),
        "url": f"/track/{data['id']}",
        "duration": data.get("duration"),
        "avg_score": data.get("avg_score"), "rating_count": data.get("rating_count", 0),
    }


def get_item(item_type, item_id):
    if item_type not in ITEM_TYPES:
        return None
    db = get_db()
    if item_type == "album":
        row = db.execute(
            """SELECT a.*, ar.name AS artist_name, ar.id AS artist_id,
                      (SELECT ROUND(AVG(score), 1) FROM ratings r
                        WHERE r.item_type = 'album' AND r.item_id = a.id) AS avg_score,
                      (SELECT COUNT(*) FROM ratings r
                        WHERE r.item_type = 'album' AND r.item_id = a.id) AS rating_count
                 FROM albums a JOIN artists ar ON ar.id = a.artist_id
                WHERE a.id = ?""",
            (item_id,),
        ).fetchone()
    else:
        row = db.execute(
            """SELECT t.*, a.title AS album_title, a.cover, a.cover_file, a.genre, a.year,
                      ar.name AS artist_name, ar.id AS artist_id,
                      (SELECT ROUND(AVG(score), 1) FROM ratings r
                        WHERE r.item_type = 'track' AND r.item_id = t.id) AS avg_score,
                      (SELECT COUNT(*) FROM ratings r
                        WHERE r.item_type = 'track' AND r.item_id = t.id) AS rating_count
                 FROM tracks t
                 JOIN albums a ON a.id = t.album_id
                 JOIN artists ar ON ar.id = a.artist_id
                WHERE t.id = ?""",
            (item_id,),
        ).fetchone()
    return item_from_row(item_type, row)


def rating_stats(item_type, item_id):
    db = get_db()
    rows = db.execute(
        "SELECT score, COUNT(*) AS c FROM ratings WHERE item_type = ? AND item_id = ? GROUP BY score",
        (item_type, item_id),
    ).fetchall()
    counts = {row["score"]: row["c"] for row in rows}
    total = sum(counts.values())
    avg = round(sum(score * count for score, count in counts.items()) / total, 1) if total else None
    distribution = [
        {"score": score, "count": counts.get(score, 0),
         "pct": round(counts.get(score, 0) * 100 / total) if total else 0}
        for score in range(10, 0, -1)
    ]
    return {"avg": avg, "count": total, "distribution": distribution}


def user_rating(user_id, item_type, item_id):
    if not user_id:
        return None
    row = get_db().execute(
        "SELECT score FROM ratings WHERE user_id = ? AND item_type = ? AND item_id = ?",
        (user_id, item_type, item_id),
    ).fetchone()
    return row["score"] if row else None


def is_favorite(user_id, item_type, item_id):
    if not user_id:
        return False
    return get_db().execute(
        "SELECT 1 FROM favorites WHERE user_id = ? AND item_type = ? AND item_id = ?",
        (user_id, item_type, item_id),
    ).fetchone() is not None


def decorate_reviews(rows):
    result = []
    for row in rows:
        review = dict(row)
        review["item"] = get_item(row["item_type"], row["item_id"])
        if review["item"]:
            result.append(review)
    return result


def review_query(extra_where="", params=(), order="r.created_at DESC", limit=None):
    sql = f"""
        SELECT r.*, u.username, u.avatar, u.avatar_file,
               (SELECT COUNT(*) FROM review_comments c WHERE c.review_id = r.id) AS comment_count
          FROM reviews r JOIN users u ON u.id = r.user_id
         {extra_where}
         ORDER BY {order}
    """
    if limit:
        sql += f" LIMIT {int(limit)}"
    return get_db().execute(sql, params).fetchall()


# --------------------------------------------------------------------------
# Аутентификация
# --------------------------------------------------------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("cabinet"))
    form = {"username": "", "email": ""}
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        form.update(username=username, email=email)
        errors = []
        if not (3 <= len(username) <= 24) or not all(ch.isalnum() or ch in "_-" for ch in username):
            errors.append("Имя пользователя: 3–24 символа, буквы, цифры, «_» или «-».")
        if "@" not in email or "." not in email.split("@")[-1]:
            errors.append("Укажите корректный адрес почты.")
        if len(password) < 8:
            errors.append("Пароль должен быть не короче 8 символов.")
        if password != confirm:
            errors.append("Пароли не совпадают.")
        db = get_db()
        if not errors and db.execute("SELECT 1 FROM users WHERE username = ? OR email = ?", (username, email)).fetchone():
            errors.append("Пользователь с таким именем или почтой уже существует.")
        if errors:
            for error in errors:
                flash(error, "error")
        else:
            cur = db.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                (username, email, generate_password_hash(password)),
            )
            db.commit()
            session["user_id"] = cur.lastrowid
            notify(cur.lastrowid, "Добро пожаловать в «Резонанс»! Настройте профиль и начните слушать.", "/settings")
            db.commit()
            flash(f"Добро пожаловать, @{username}!", "success")
            return redirect(url_for("cabinet"))
    return render_template("auth/register.html", form=form)


@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("cabinet"))
    form = {"login": ""}
    if request.method == "POST":
        login_value = request.form.get("login", "").strip()
        password = request.form.get("password", "")
        form["login"] = login_value
        row = get_db().execute(
            "SELECT * FROM users WHERE username = ? OR email = ?", (login_value, login_value)
        ).fetchone()
        if row is None or not check_password_hash(row["password_hash"], password):
            flash("Неверное имя пользователя или пароль.", "error")
        else:
            session.clear()
            session["user_id"] = row["id"]
            flash(f"С возвращением, @{row['username']}!", "success")
            nxt = request.form.get("next") or request.args.get("next")
            if nxt and nxt.startswith("/") and not nxt.startswith("//"):
                return redirect(nxt)
            return redirect(url_for("cabinet"))
    return render_template("auth/login.html", form=form)


@app.post("/logout")
def logout():
    session.clear()
    flash("Вы вышли из аккаунта.", "info")
    return redirect(url_for("home"))


# --------------------------------------------------------------------------
# Главная и каталог
# --------------------------------------------------------------------------
def album_card_query(where="", params=(), order="COALESCE(avg_score, 0) DESC, rating_count DESC", limit=None, offset=None):
    sql = f"""
        SELECT a.*, ar.name AS artist_name, ar.id AS artist_id,
               (SELECT ROUND(AVG(score), 1) FROM ratings r
                 WHERE r.item_type = 'album' AND r.item_id = a.id) AS avg_score,
               (SELECT COUNT(*) FROM ratings r
                 WHERE r.item_type = 'album' AND r.item_id = a.id) AS rating_count
          FROM albums a JOIN artists ar ON ar.id = a.artist_id
         {where}
         ORDER BY {order}
    """
    params = list(params)
    if limit is not None:
        sql += " LIMIT ?"
        params.append(limit)
    if offset:
        sql += " OFFSET ?"
        params.append(offset)
    return get_db().execute(sql, params).fetchall()


def track_card_query(where="", params=(), order="COALESCE(avg_score, 0) DESC, rating_count DESC", limit=None, offset=None):
    sql = f"""
        SELECT t.*, a.title AS album_title, a.cover, a.cover_file, a.genre, a.year, a.id AS album_id,
               ar.name AS artist_name, ar.id AS artist_id,
               (SELECT ROUND(AVG(score), 1) FROM ratings r
                 WHERE r.item_type = 'track' AND r.item_id = t.id) AS avg_score,
               (SELECT COUNT(*) FROM ratings r
                 WHERE r.item_type = 'track' AND r.item_id = t.id) AS rating_count
          FROM tracks t
          JOIN albums a ON a.id = t.album_id
          JOIN artists ar ON ar.id = a.artist_id
         {where}
         ORDER BY {order}
    """
    params = list(params)
    if limit is not None:
        sql += " LIMIT ?"
        params.append(limit)
    if offset:
        sql += " OFFSET ?"
        params.append(offset)
    return get_db().execute(sql, params).fetchall()


def chart_tracks(days=None, limit=8):
    """Лучшие треки за период по числу оценок и средней оценке."""
    time_filter = ""
    params = []
    if days:
        time_filter = " AND r.created_at >= datetime('now', ?)"
        params.append(f"-{days} days")
    rows = get_db().execute(
        f"""SELECT t.*, a.title AS album_title, a.cover, a.cover_file, a.genre,
                   a.year, a.id AS album_id, ar.name AS artist_name, ar.id AS artist_id,
                   (SELECT ROUND(AVG(score), 1) FROM ratings r
                     WHERE r.item_type = 'track' AND r.item_id = t.id{time_filter}) AS avg_score,
                   (SELECT COUNT(*) FROM ratings r
                     WHERE r.item_type = 'track' AND r.item_id = t.id{time_filter}) AS rating_count
              FROM tracks t
              JOIN albums a ON a.id = t.album_id
              JOIN artists ar ON ar.id = a.artist_id
             WHERE (SELECT COUNT(*) FROM ratings r
                     WHERE r.item_type = 'track' AND r.item_id = t.id{time_filter}) > 0
             ORDER BY rating_count DESC, avg_score DESC
             LIMIT ?""",
        params * 3 + [limit],
    ).fetchall()
    return [item_from_row("track", row) for row in rows]


def popular_artists(limit=6):
    return get_db().execute(
        """SELECT ar.*,
                  (SELECT COUNT(*) FROM ratings r
                    WHERE r.item_type = 'album'
                      AND r.item_id IN (SELECT id FROM albums WHERE artist_id = ar.id)) AS album_ratings,
                  (SELECT COUNT(*) FROM ratings r
                    WHERE r.item_type = 'track'
                      AND r.item_id IN (SELECT t.id FROM tracks t
                                         JOIN albums a ON a.id = t.album_id
                                        WHERE a.artist_id = ar.id)) AS track_ratings,
                  (SELECT COUNT(*) FROM tracks t
                    JOIN albums a ON a.id = t.album_id
                   WHERE a.artist_id = ar.id) AS track_count,
                  (SELECT a.cover_file FROM albums a
                    WHERE a.artist_id = ar.id AND a.cover_file != ''
                    ORDER BY a.year DESC LIMIT 1) AS top_cover
             FROM artists ar
             ORDER BY album_ratings DESC, track_ratings DESC, ar.name COLLATE NOCASE
             LIMIT ?""",
        (limit,),
    ).fetchall()


@app.route("/charts")
def charts():
    period = request.args.get("period", "week")
    if period not in ("week", "month", "all"):
        period = "week"
    days = {"week": 7, "month": 30, "all": None}[period]
    return render_template("charts.html", tracks=chart_tracks(days, 10), period=period)


@app.route("/")
def home():
    db = get_db()
    top_albums = [item_from_row("album", row) for row in album_card_query(limit=5)]
    new_albums = [item_from_row("album", row) for row in album_card_query(order="a.year DESC, a.created_at DESC", limit=4)]
    year_albums = [
        item_from_row("album", row)
        for row in album_card_query(
            "WHERE a.year >= ?", (2026,), order="COALESCE(avg_score, 0) DESC, a.year DESC", limit=6
        )
    ]
    latest_reviews = decorate_reviews(review_query(limit=4))
    stats = {
        "albums": db.execute("SELECT COUNT(*) c FROM albums").fetchone()["c"],
        "tracks": db.execute("SELECT COUNT(*) c FROM tracks").fetchone()["c"],
        "reviews": db.execute("SELECT COUNT(*) c FROM reviews").fetchone()["c"],
        "users": db.execute("SELECT COUNT(*) c FROM users").fetchone()["c"],
        "ratings": db.execute("SELECT COUNT(*) c FROM ratings").fetchone()["c"],
    }
    discovery = album_card_query(order="RANDOM()", limit=1)
    return render_template(
        "home.html", top_albums=top_albums, new_albums=new_albums,
        latest_reviews=latest_reviews, stats=stats, year_albums=year_albums,
        popular_tracks=chart_tracks(limit=5), popular_artist_rows=popular_artists(limit=6),
        discovery=item_from_row("album", discovery[0]) if discovery else None,
    )


@app.route("/catalog")
def catalog():
    db = get_db()
    q = request.args.get("q", "").strip()
    genre = request.args.get("genre", "").strip()
    year = request.args.get("year", type=int)
    artist_id = request.args.get("artist", type=int)
    sort = request.args.get("sort", "rating")
    kind = request.args.get("type", "albums")
    if kind not in ("albums", "tracks"):
        kind = "albums"
    page = max(1, request.args.get("page", 1, type=int))
    per_page = 9

    order_map = {
        "rating": "COALESCE(avg_score, 0) DESC, rating_count DESC",
        "new": "a.year DESC, a.created_at DESC" if kind == "albums" else "a.year DESC, t.id DESC",
        "title": "a.title COLLATE NOCASE ASC" if kind == "albums" else "t.title COLLATE NOCASE ASC",
    }
    order = order_map.get(sort, order_map["rating"])

    if kind == "albums":
        where, params = "WHERE 1=1", []
        if q:
            where += " AND (a.title LIKE ? OR ar.name LIKE ?)"
            params += [f"%{q}%", f"%{q}%"]
        if genre:
            where += " AND a.genre = ?"
            params.append(genre)
        if year:
            where += " AND a.year = ?"
            params.append(year)
        if artist_id:
            where += " AND ar.id = ?"
            params.append(artist_id)
        total = db.execute(
            f"SELECT COUNT(*) c FROM albums a JOIN artists ar ON ar.id = a.artist_id {where}", params
        ).fetchone()["c"]
        rows = album_card_query(where, params, order, per_page, (page - 1) * per_page)
        items = [item_from_row("album", row) for row in rows]
    else:
        where, params = "WHERE 1=1", []
        if q:
            where += " AND (t.title LIKE ? OR ar.name LIKE ? OR a.title LIKE ?)"
            params += [f"%{q}%", f"%{q}%", f"%{q}%"]
        if genre:
            where += " AND a.genre = ?"
            params.append(genre)
        if year:
            where += " AND a.year = ?"
            params.append(year)
        if artist_id:
            where += " AND ar.id = ?"
            params.append(artist_id)
        total = db.execute(
            f"""SELECT COUNT(*) c FROM tracks t JOIN albums a ON a.id = t.album_id
                JOIN artists ar ON ar.id = a.artist_id {where}""", params
        ).fetchone()["c"]
        rows = track_card_query(where, params, order, per_page, (page - 1) * per_page)
        items = [item_from_row("track", row) for row in rows]

    genres = [row["genre"] for row in db.execute(
        "SELECT DISTINCT genre FROM albums ORDER BY genre COLLATE NOCASE"
    )]
    years = [row["year"] for row in db.execute(
        "SELECT DISTINCT year FROM albums ORDER BY year DESC"
    )]
    all_artists = db.execute("SELECT id, name FROM artists ORDER BY name COLLATE NOCASE").fetchall()
    pages = max(1, (total + per_page - 1) // per_page)
    return render_template(
        "catalog.html", items=items, genres=genres, years=years, all_artists=all_artists,
        q=q, genre=genre, year=year, artist_id=artist_id, sort=sort, kind=kind,
        page=page, pages=pages, total=total,
    )


@app.route("/artists")
def artists_page():
    rows = get_db().execute(
        """SELECT ar.*,
                  (SELECT COUNT(*) FROM albums a WHERE a.artist_id = ar.id) AS album_count,
                  (SELECT COUNT(*) FROM tracks t JOIN albums a ON a.id = t.album_id
                    WHERE a.artist_id = ar.id) AS track_count,
                  (SELECT a.cover_file FROM albums a
                    WHERE a.artist_id = ar.id AND a.cover_file != ''
                    ORDER BY a.year DESC LIMIT 1) AS top_cover,
                  (SELECT a.title FROM albums a
                    WHERE a.artist_id = ar.id ORDER BY a.year DESC LIMIT 1) AS top_album,
                  (SELECT ROUND(AVG(r.score), 1) FROM ratings r
                    WHERE r.item_type = 'album'
                      AND r.item_id IN (SELECT id FROM albums WHERE artist_id = ar.id)) AS avg_score
             FROM artists ar ORDER BY ar.name COLLATE NOCASE"""
    ).fetchall()
    return render_template("artists.html", artists=rows)


@app.route("/artist/<int:artist_id>")
def artist_page(artist_id):
    db = get_db()
    artist = db.execute("SELECT * FROM artists WHERE id = ?", (artist_id,)).fetchone()
    if artist is None:
        abort(404)
    albums = [
        item_from_row("album", row)
        for row in album_card_query("WHERE a.artist_id = ?", (artist_id,), order="a.year DESC")
    ]
    tracks = [
        item_from_row("track", row)
        for row in track_card_query(
            "WHERE ar.id = ?", (artist_id,),
            order="COALESCE(avg_score, 0) DESC, rating_count DESC", limit=8,
        )
    ]
    track_count = db.execute(
        "SELECT COUNT(*) c FROM tracks t JOIN albums a ON a.id = t.album_id WHERE a.artist_id = ?",
        (artist_id,),
    ).fetchone()["c"]
    avg_score = db.execute(
        """SELECT ROUND(AVG(score), 1) FROM ratings
            WHERE item_type = 'album' AND item_id IN (SELECT id FROM albums WHERE artist_id = ?)""",
        (artist_id,),
    ).fetchone()[0]
    return render_template(
        "artist.html", artist=artist, albums=albums, tracks=tracks,
        track_count=track_count, avg_score=avg_score,
    )


@app.route("/search")
def search_page():
    q = request.args.get("q", "").strip()
    source = request.args.get("source", "").strip()
    valid_sources = {p["id"] for p in music_search.PROVIDERS}
    if source not in valid_sources:
        source = ""
    local_albums, local_tracks = [], []
    external = []
    providers = music_search.provider_status()
    if q:
        local_albums = [
            item_from_row("album", row)
            for row in album_card_query(
                "WHERE a.title LIKE ? OR ar.name LIKE ?", (f"%{q}%", f"%{q}%"), limit=4
            )
        ]
        local_tracks = [
            item_from_row("track", row)
            for row in track_card_query(
                "WHERE t.title LIKE ? OR ar.name LIKE ? OR a.title LIKE ?",
                (f"%{q}%", f"%{q}%", f"%{q}%"), limit=5,
            )
        ]
        external, providers = music_search.search_music(q, source or None)
    return render_template(
        "search.html", q=q, source=source, local_albums=local_albums,
        local_tracks=local_tracks, external=external, providers=providers,
    )


IMPORT_IMAGE_HOSTS = (
    "mzstatic.com", "dzcdn.net", "scdn.co", "sndcdn.com",
    "googleusercontent.com", "yandex.net", "yandex.ru", "apple.com",
)


def save_import_cover(url, album_id):
    """Скачивает обложку только с известных музыкальных CDN."""
    if not url:
        return ""
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not any(
        host == allowed or host.endswith("." + allowed) for allowed in IMPORT_IMAGE_HOSTS
    ):
        return ""
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "Resonance/1.0"})
        with urllib.request.urlopen(request, timeout=15) as response:
            content_type = response.headers.get("Content-Type", "")
            if not content_type.startswith("image/"):
                return ""
            data = response.read(3 * 1024 * 1024 + 1)
    except Exception:  # noqa: BLE001
        return ""
    if len(data) > 3 * 1024 * 1024:
        return ""
    ext = "png" if "png" in content_type else "webp" if "webp" in content_type else "jpg"
    folder = os.path.join(MEDIA_ROOT, "uploads", "covers")
    os.makedirs(folder, exist_ok=True)
    filename = f"imported_album_{album_id}.{ext}"
    with open(os.path.join(folder, filename), "wb") as file:
        file.write(data)
    return f"uploads/covers/{filename}"


@app.post("/import-track")
@login_required
def import_track():
    title = request.form.get("title", "").strip()[:200]
    raw_artist = request.form.get("artist", "").strip()[:200]
    album_title = request.form.get("album", "").strip()[:200]
    cover_url = request.form.get("cover", "").strip()[:500]
    source = request.form.get("source", "").strip()[:60]
    source_url = request.form.get("source_url", "").strip()[:500]
    year = request.form.get("year", type=int)
    if not title or not raw_artist:
        flash("Не хватает названия трека или исполнителя.", "error")
        return redirect(url_for("search_page"))
    if source_url and not source_url.startswith(("https://", "http://")):
        source_url = ""
    if not year or not 1900 <= year <= datetime.now().year + 1:
        year = datetime.now().year

    artist_parts = [
        part.strip() for part in re.split(r"\s*(?:&|,|\bfeat\.?\b|\bft\.?\b)\s*", raw_artist)
        if part.strip()
    ]
    artist_name = artist_parts[0] if artist_parts else raw_artist
    feat = ", ".join(artist_parts[1:])
    if not album_title:
        album_title = f"{title} — Single"

    db = get_db()
    artist = db.execute("SELECT id FROM artists WHERE name = ? COLLATE NOCASE", (artist_name,)).fetchone()
    if artist:
        artist_id = artist["id"]
    else:
        cur = db.execute(
            "INSERT INTO artists (name, genre, country, bio) VALUES (?, 'другое', '', ?)",
            (artist_name, f"Артист добавлен из поиска {source or 'музыкальной площадки'}."),
        )
        artist_id = cur.lastrowid

    album = db.execute(
        "SELECT id, cover_file FROM albums WHERE artist_id = ? AND title = ? COLLATE NOCASE",
        (artist_id, album_title),
    ).fetchone()
    if album:
        album_id = album["id"]
    else:
        cur = db.execute(
            """INSERT INTO albums (artist_id, title, year, genre, cover, description)
               VALUES (?, ?, ?, 'другое', 'noir', ?)""",
            (artist_id, album_title, year,
             f"Импортировано из поиска {source or 'музыкальной площадки'}."),
        )
        album_id = cur.lastrowid
        cover_file = save_import_cover(cover_url, album_id)
        if cover_file:
            db.execute("UPDATE albums SET cover_file = ? WHERE id = ?", (cover_file, album_id))
    if not album or not album["cover_file"]:
        cover_file = save_import_cover(cover_url, album_id)
        if cover_file:
            db.execute("UPDATE albums SET cover_file = ? WHERE id = ?", (cover_file, album_id))

    existing = db.execute(
        "SELECT id FROM tracks WHERE album_id = ? AND title = ? COLLATE NOCASE",
        (album_id, title),
    ).fetchone()
    if existing:
        db.execute(
            """UPDATE tracks SET source_url = CASE WHEN source_url = '' THEN ? ELSE source_url END,
                                source_name = CASE WHEN source_name = '' THEN ? ELSE source_name END,
                                feat = CASE WHEN feat = '' THEN ? ELSE feat END
                WHERE id = ?""",
            (source_url, source, feat, existing["id"]),
        )
        track_id = existing["id"]
        flash("Трек уже был в каталоге — обновил ссылку на площадку.", "info")
    else:
        position = db.execute(
            "SELECT COALESCE(MAX(position), 0) + 1 FROM tracks WHERE album_id = ?", (album_id,)
        ).fetchone()[0]
        cur = db.execute(
            """INSERT INTO tracks (album_id, title, feat, source_url, source_name, duration, position)
               VALUES (?, ?, ?, ?, ?, 180, ?)""",
            (album_id, title, feat, source_url, source, position),
        )
        track_id = cur.lastrowid
        flash("Трек добавлен в каталог.", "success")
    db.commit()
    return redirect(url_for("track_page", track_id=track_id))


# --------------------------------------------------------------------------
# Альбомы и треки
# --------------------------------------------------------------------------
@app.route("/album/<int:album_id>")
def album_page(album_id):
    db = get_db()
    album = get_item("album", album_id)
    if album is None:
        abort(404)
    record_view("album", album_id)
    artist = db.execute("SELECT * FROM artists WHERE id = ?", (album["artist_id"],)).fetchone()
    tracks = [
        item_from_row("track", row)
        for row in track_card_query("WHERE t.album_id = ?", (album_id,), order="t.position ASC")
    ]
    stats = rating_stats("album", album_id)
    reviews = decorate_reviews(review_query("WHERE r.item_type = 'album' AND r.item_id = ?", (album_id,)))
    related = [
        item_from_row("album", row)
        for row in album_card_query(
            "WHERE a.genre = ? AND a.id != ?", (album["genre"], album_id), limit=3, order="RANDOM()"
        )
    ]
    favorite_count = db.execute(
        "SELECT COUNT(*) c FROM favorites WHERE item_type = 'album' AND item_id = ?", (album_id,)
    ).fetchone()["c"]
    return render_template(
        "album.html", album=album, artist=artist, tracks=tracks, stats=stats,
        reviews=reviews, related=related, favorite_count=favorite_count,
        my_rating=user_rating(g.user["id"] if g.user else None, "album", album_id),
        my_favorite=is_favorite(g.user["id"] if g.user else None, "album", album_id),
    )


@app.route("/track/<int:track_id>")
def track_page(track_id):
    track = get_item("track", track_id)
    if track is None:
        abort(404)
    record_view("track", track_id)
    db = get_db()
    album = get_item("album", track["album_id"])
    stats = rating_stats("track", track_id)
    reviews = decorate_reviews(review_query("WHERE r.item_type = 'track' AND r.item_id = ?", (track_id,)))
    siblings = [
        item_from_row("track", row)
        for row in track_card_query("WHERE t.album_id = ? AND t.id != ?", (track["album_id"], track_id), order="t.position ASC", limit=4)
    ]
    return render_template(
        "track.html", track=track, album=album, stats=stats, reviews=reviews, siblings=siblings,
        has_audio=find_track_audio(track_id) is not None,
        my_rating=user_rating(g.user["id"] if g.user else None, "track", track_id),
        my_favorite=is_favorite(g.user["id"] if g.user else None, "track", track_id),
    )


def looks_like_mp3(data: bytes) -> bool:
    if data.startswith(b"ID3"):
        return True
    head = data[:4096]
    return any(head[i] == 0xFF and (head[i + 1] & 0xE0) == 0xE0 for i in range(len(head) - 1))


@app.post("/track/<int:track_id>/audio")
@login_required
def upload_track_audio(track_id):
    if get_db().execute("SELECT 1 FROM tracks WHERE id = ?", (track_id,)).fetchone() is None:
        abort(404)
    upload = request.files.get("audio")
    if upload is None or not upload.filename:
        flash("Выберите MP3-файл.", "error")
        return redirect(url_for("track_page", track_id=track_id) + "#audio")
    data = upload.read()
    if not data:
        flash("Файл пустой.", "error")
        return redirect(url_for("track_page", track_id=track_id) + "#audio")
    if len(data) > 40 * 1024 * 1024:
        flash("MP3 должен быть не больше 40 МБ.", "error")
        return redirect(url_for("track_page", track_id=track_id) + "#audio")
    if not looks_like_mp3(data):
        flash("Это не похоже на MP3-файл.", "error")
        return redirect(url_for("track_page", track_id=track_id) + "#audio")
    os.makedirs(MEDIA_AUDIO, exist_ok=True)
    with open(os.path.join(MEDIA_AUDIO, f"track_{track_id}.mp3"), "wb") as f:
        f.write(data)
    flash("Аудио добавлено — теперь трек играет в оригинале.", "success")
    return redirect(url_for("track_page", track_id=track_id) + "#audio")


@app.route("/audio/<int:track_id>")
@app.route("/audio/<int:track_id>.wav")
def track_audio(track_id):
    """Отдаёт загруженный MP3 трека или синтезированное демо-превью."""
    track = get_db().execute(
        "SELECT id, album_id, position FROM tracks WHERE id = ?", (track_id,)
    ).fetchone()
    if track is None:
        abort(404)
    uploaded = find_track_audio(track_id)
    if uploaded:
        return send_file(uploaded, mimetype="audio/mpeg", conditional=True)
    data = generate_preview(track_id * 7919 + track["album_id"] * 131 + track["position"])
    headers = {"Accept-Ranges": "bytes", "Cache-Control": "public, max-age=86400"}
    match = re.match(r"bytes=(\d*)-(\d*)", request.headers.get("Range", ""))
    if match:
        start_s, end_s = match.groups()
        if start_s:
            start = int(start_s)
            end = int(end_s) if end_s else len(data) - 1
        else:
            length = int(end_s or 0)
            start = max(0, len(data) - length)
            end = len(data) - 1
        end = min(end, len(data) - 1)
        if start <= end:
            chunk = data[start:end + 1]
            headers.update({
                "Content-Range": f"bytes {start}-{end}/{len(data)}",
                "Content-Length": str(len(chunk)),
            })
            return Response(chunk, status=206, mimetype="audio/wav", headers=headers)
    headers["Content-Length"] = str(len(data))
    return Response(data, mimetype="audio/wav", headers=headers)


# --------------------------------------------------------------------------
# Оценки и избранное
# --------------------------------------------------------------------------
@app.post("/rate/<item_type>/<int:item_id>")
@login_required
def rate(item_type, item_id):
    if item_type not in ITEM_TYPES or get_item(item_type, item_id) is None:
        abort(404)
    score = request.form.get("score", type=int)
    if score is None or not 1 <= score <= 10:
        flash("Оценка должна быть от 1 до 10.", "error")
        return back()
    db = get_db()
    db.execute(
        """INSERT INTO ratings (user_id, item_type, item_id, score)
           VALUES (?, ?, ?, ?)
           ON CONFLICT (user_id, item_type, item_id)
           DO UPDATE SET score = excluded.score, created_at = datetime('now')""",
        (g.user["id"], item_type, item_id, score),
    )
    db.commit()
    flash(f"Ваша оценка: {score}/10.", "success")
    return back(f"/{item_type}/{item_id}")


@app.post("/favorite/<item_type>/<int:item_id>")
@login_required
def toggle_favorite(item_type, item_id):
    if item_type not in ITEM_TYPES or get_item(item_type, item_id) is None:
        abort(404)
    db = get_db()
    existing = db.execute(
        "SELECT id FROM favorites WHERE user_id = ? AND item_type = ? AND item_id = ?",
        (g.user["id"], item_type, item_id),
    ).fetchone()
    if existing:
        db.execute("DELETE FROM favorites WHERE id = ?", (existing["id"],))
        flash("Удалено из избранного.", "info")
    else:
        db.execute(
            "INSERT INTO favorites (user_id, item_type, item_id) VALUES (?, ?, ?)",
            (g.user["id"], item_type, item_id),
        )
        flash("Добавлено в избранное.", "success")
    db.commit()
    return back(f"/{item_type}/{item_id}")


# --------------------------------------------------------------------------
# Рецензии и комментарии
# --------------------------------------------------------------------------
@app.route("/reviews")
def reviews_page():
    sort = request.args.get("sort", "new")
    item_type = request.args.get("type", "")
    where, params = "WHERE 1=1", []
    if item_type in ITEM_TYPES:
        where += " AND r.item_type = ?"
        params.append(item_type)
    order = "r.score DESC, r.created_at DESC" if sort == "top" else "r.created_at DESC"
    rows = decorate_reviews(review_query(where, params, order))
    return render_template("reviews.html", reviews=rows, sort=sort, item_type=item_type)


@app.route("/review/<int:review_id>")
def review_page(review_id):
    db = get_db()
    row = db.execute(
        """SELECT r.*, u.username, u.avatar, u.avatar_file, u.bio, u.id AS author_id,
                  (SELECT COUNT(*) FROM review_comments c WHERE c.review_id = r.id) AS comment_count
             FROM reviews r JOIN users u ON u.id = r.user_id WHERE r.id = ?""",
        (review_id,),
    ).fetchone()
    if row is None:
        abort(404)
    review = dict(row)
    review["item"] = get_item(row["item_type"], row["item_id"])
    if review["item"] is None:
        abort(404)
    comments = db.execute(
        """SELECT c.*, u.username, u.avatar, u.avatar_file FROM review_comments c
           JOIN users u ON u.id = c.user_id WHERE c.review_id = ? ORDER BY c.created_at ASC""",
        (review_id,),
    ).fetchall()
    return render_template("review.html", review=review, comments=comments)


@app.post("/review/<item_type>/<int:item_id>")
@login_required
def create_review(item_type, item_id):
    item = get_item(item_type, item_id) if item_type in ITEM_TYPES else None
    if item is None:
        abort(404)
    title = request.form.get("title", "").strip()
    body = request.form.get("body", "").strip()
    score = request.form.get("score", type=int)
    if not (3 <= len(title) <= 140):
        flash("Заголовок рецензии: от 3 до 140 символов.", "error")
        return redirect(item["url"] + "#reviews")
    if not (20 <= len(body) <= 8000):
        flash("Текст рецензии: от 20 до 8000 символов.", "error")
        return redirect(item["url"] + "#reviews")
    if score is None or not 1 <= score <= 10:
        flash("Поставьте оценку от 1 до 10.", "error")
        return redirect(item["url"] + "#reviews")
    db = get_db()
    db.execute(
        "INSERT INTO reviews (user_id, item_type, item_id, title, body, score) VALUES (?, ?, ?, ?, ?, ?)",
        (g.user["id"], item_type, item_id, title, body, score),
    )
    for row in db.execute(
        "SELECT user_id FROM favorites WHERE item_type = ? AND item_id = ? AND user_id != ?",
        (item_type, item_id, g.user["id"]),
    ).fetchall():
        notify(row["user_id"], f"Новая рецензия на «{item['title']}» от @{g.user['username']}", item["url"])
    db.commit()
    flash("Рецензия опубликована.", "success")
    return redirect(item["url"] + "#reviews")


@app.post("/review/<int:review_id>/comment")
@login_required
def add_review_comment(review_id):
    db = get_db()
    review = db.execute("SELECT * FROM reviews WHERE id = ?", (review_id,)).fetchone()
    if review is None:
        abort(404)
    body = request.form.get("body", "").strip()
    if not (1 <= len(body) <= 2000):
        flash("Комментарий: от 1 до 2000 символов.", "error")
        return redirect(url_for("review_page", review_id=review_id) + "#comments")
    db.execute(
        "INSERT INTO review_comments (review_id, user_id, body) VALUES (?, ?, ?)",
        (review_id, g.user["id"], body),
    )
    if review["user_id"] != g.user["id"]:
        notify(review["user_id"], f"@{g.user['username']} прокомментировал вашу рецензию",
               url_for("review_page", review_id=review_id))
    db.commit()
    flash("Комментарий добавлен.", "success")
    return redirect(url_for("review_page", review_id=review_id) + "#comments")


# --------------------------------------------------------------------------
# Обсуждения
# --------------------------------------------------------------------------
@app.route("/discussions")
def discussions():
    db = get_db()
    threads = db.execute(
        """SELECT t.*, u.username, u.avatar, u.avatar_file,
                  (SELECT COUNT(*) FROM posts p WHERE p.thread_id = t.id) AS reply_count,
                  (SELECT MAX(created_at) FROM posts p WHERE p.thread_id = t.id) AS last_reply
             FROM threads t JOIN users u ON u.id = t.user_id
            ORDER BY COALESCE(last_reply, t.created_at) DESC"""
    ).fetchall()
    return render_template("discussions.html", threads=threads)


@app.post("/discussions")
@login_required
def create_thread():
    title = request.form.get("title", "").strip()
    body = request.form.get("body", "").strip()
    if not (5 <= len(title) <= 140):
        flash("Заголовок темы: от 5 до 140 символов.", "error")
        return redirect(url_for("discussions"))
    if not (10 <= len(body) <= 5000):
        flash("Текст темы: от 10 до 5000 символов.", "error")
        return redirect(url_for("discussions"))
    db = get_db()
    cur = db.execute("INSERT INTO threads (user_id, title, body) VALUES (?, ?, ?)", (g.user["id"], title, body))
    db.commit()
    flash("Тема создана.", "success")
    return redirect(url_for("thread_page", thread_id=cur.lastrowid))


@app.route("/discussions/<int:thread_id>")
def thread_page(thread_id):
    db = get_db()
    thread = db.execute(
        """SELECT t.*, u.username, u.avatar, u.avatar_file FROM threads t
           JOIN users u ON u.id = t.user_id WHERE t.id = ?""",
        (thread_id,),
    ).fetchone()
    if thread is None:
        abort(404)
    posts = db.execute(
        """SELECT p.*, u.username, u.avatar, u.avatar_file FROM posts p
           JOIN users u ON u.id = p.user_id WHERE p.thread_id = ? ORDER BY p.created_at ASC""",
        (thread_id,),
    ).fetchall()
    return render_template("thread.html", thread=thread, posts=posts)


@app.post("/discussions/<int:thread_id>/reply")
@login_required
def reply_thread(thread_id):
    db = get_db()
    thread = db.execute("SELECT * FROM threads WHERE id = ?", (thread_id,)).fetchone()
    if thread is None:
        abort(404)
    body = request.form.get("body", "").strip()
    if not (1 <= len(body) <= 3000):
        flash("Ответ: от 1 до 3000 символов.", "error")
        return redirect(url_for("thread_page", thread_id=thread_id))
    db.execute("INSERT INTO posts (thread_id, user_id, body) VALUES (?, ?, ?)", (thread_id, g.user["id"], body))
    if thread["user_id"] != g.user["id"]:
        notify(thread["user_id"], f"@{g.user['username']} ответил в вашей теме «{thread['title']}»",
               url_for("thread_page", thread_id=thread_id))
    db.commit()
    return redirect(url_for("thread_page", thread_id=thread_id) + "#posts")


# --------------------------------------------------------------------------
# Профили, кабинет, настройки
# --------------------------------------------------------------------------
def user_stats(user_id):
    db = get_db()
    row = db.execute(
        """SELECT
             (SELECT COUNT(*) FROM ratings WHERE user_id = ?) AS ratings,
             (SELECT ROUND(AVG(score), 1) FROM ratings WHERE user_id = ?) AS avg_given,
             (SELECT COUNT(*) FROM reviews WHERE user_id = ?) AS reviews,
             (SELECT COUNT(*) FROM favorites WHERE user_id = ?) AS favorites,
             (SELECT COUNT(*) FROM threads WHERE user_id = ?) AS threads,
             (SELECT COUNT(*) FROM posts WHERE user_id = ?) AS posts,
             (SELECT COUNT(*) FROM review_comments WHERE user_id = ?) AS comments
        """,
        (user_id,) * 7,
    ).fetchone()
    return dict(row)


def achievements_for(user_id):
    stats = user_stats(user_id)
    db = get_db()
    genres = db.execute(
        """SELECT COUNT(DISTINCT a.genre) AS c FROM (
             SELECT item_type, item_id FROM favorites WHERE user_id = ?
             UNION ALL
             SELECT item_type, item_id FROM ratings WHERE user_id = ?
           ) x JOIN albums a ON a.id = x.item_id AND x.item_type = 'album'""",
        (user_id, user_id),
    ).fetchone()["c"]
    dialogue = stats["posts"] + stats["comments"]
    data = [
        ("first_echo", "Первый отзвук", "Поставить первую оценку", stats["ratings"], 1),
        ("critic", "Критик", "Написать первую рецензию", stats["reviews"], 1),
        ("collector", "Коллекционер", "Оценить 10 релизов и треков", stats["ratings"], 10),
        ("meloman", "Меломан", "Добавить 5 записей в избранное", stats["favorites"], 5),
        ("voice", "Голос сцены", "Создать тему в обсуждениях", stats["threads"], 1),
        ("talker", "Собеседник", "Оставить 5 ответов и комментариев", dialogue, 5),
        ("golden_ear", "Золотой слух", "Поставить 25 оценок", stats["ratings"], 25),
        ("polyglot", "Полиглот", "Собрать 4 разных жанра", genres, 4),
    ]
    return [
        {"key": key, "title": title, "desc": desc, "progress": min(value, goal),
         "goal": goal, "unlocked": value >= goal}
        for key, title, desc, value, goal in data
    ]


@app.route("/users/<username>")
def user_page(username):
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    if user is None:
        abort(404)
    stats = user_stats(user["id"])
    reviews = decorate_reviews(review_query("WHERE r.user_id = ?", (user["id"],), limit=6))
    favorites = db.execute(
        "SELECT item_type, item_id FROM favorites WHERE user_id = ? ORDER BY created_at DESC LIMIT 8",
        (user["id"],),
    ).fetchall()
    favorite_items = [get_item(row["item_type"], row["item_id"]) for row in favorites]
    favorite_items = [item for item in favorite_items if item]
    threads = db.execute(
        "SELECT * FROM threads WHERE user_id = ? ORDER BY created_at DESC LIMIT 5", (user["id"],)
    ).fetchall()
    return render_template(
        "user.html", profile=user, stats=stats, achievements=achievements_for(user["id"]),
        reviews=reviews, favorite_items=favorite_items, threads=threads,
    )


@app.route("/cabinet")
@login_required
def cabinet():
    db = get_db()
    stats = user_stats(g.user["id"])
    reviews = decorate_reviews(review_query("WHERE r.user_id = ?", (g.user["id"],), limit=5))
    ratings = db.execute(
        """SELECT r.* FROM ratings r WHERE r.user_id = ? ORDER BY r.created_at DESC LIMIT 10""",
        (g.user["id"],),
    ).fetchall()
    rated_items = [(dict(row), get_item(row["item_type"], row["item_id"])) for row in ratings]
    rated_items = [(row, item) for row, item in rated_items if item]
    threads = db.execute(
        "SELECT * FROM threads WHERE user_id = ? ORDER BY created_at DESC LIMIT 5", (g.user["id"],)
    ).fetchall()
    notifications = db.execute(
        "SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC LIMIT 5", (g.user["id"],)
    ).fetchall()
    feedback_items = db.execute(
        "SELECT * FROM feedback WHERE user_id = ? ORDER BY created_at DESC LIMIT 5", (g.user["id"],)
    ).fetchall()
    return render_template(
        "cabinet.html", stats=stats, achievements=achievements_for(g.user["id"]),
        reviews=reviews, rated_items=rated_items, threads=threads,
        notifications=notifications, feedback_items=feedback_items,
        history_items=recent_history(g.user["id"], 5),
    )


@app.route("/favorites")
@login_required
def favorites():
    rows = get_db().execute(
        "SELECT item_type, item_id, created_at FROM favorites WHERE user_id = ? ORDER BY created_at DESC",
        (g.user["id"],),
    ).fetchall()
    albums, tracks = [], []
    for row in rows:
        item = get_item(row["item_type"], row["item_id"])
        if item:
            (albums if row["item_type"] == "album" else tracks).append(item)
    return render_template("favorites.html", albums=albums, tracks=tracks)


def detect_image_ext(data: bytes):
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def remove_avatar_file(rel_path: str):
    if not rel_path or not rel_path.startswith("uploads/avatars/"):
        return
    folder = os.path.normpath(os.path.join(MEDIA_ROOT, "uploads", "avatars"))
    full = os.path.normpath(os.path.join(MEDIA_ROOT, rel_path))
    if os.path.commonpath([full, folder]) == folder and os.path.isfile(full):
        os.remove(full)


@app.route("/history")
@login_required
def history():
    return render_template("history.html", items=recent_history(g.user["id"], 60))


@app.route("/settings", methods=["GET"])
@login_required
def settings():
    return render_template("settings.html", avatars=sorted(AVATARS))


@app.post("/settings/profile")
@login_required
def settings_profile():
    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip().lower()
    bio = request.form.get("bio", "").strip()
    avatar = request.form.get("avatar", "gold")
    remove_avatar = request.form.get("avatar_remove") == "1"
    errors = []
    if not (3 <= len(username) <= 24) or not all(ch.isalnum() or ch in "_-" for ch in username):
        errors.append("Имя пользователя: 3–24 символа, буквы, цифры, «_» или «-».")
    if "@" not in email or "." not in email.split("@")[-1]:
        errors.append("Укажите корректный адрес почты.")
    if len(bio) > 500:
        errors.append("О себе: не больше 500 символов.")
    if avatar not in AVATARS:
        errors.append("Неизвестный вариант аватара.")

    upload = request.files.get("avatar_upload")
    avatar_bytes = None
    avatar_ext = None
    if upload and upload.filename:
        avatar_bytes = upload.read()
        avatar_ext = detect_image_ext(avatar_bytes)
        if avatar_ext is None:
            errors.append("Аватар: подойдут только PNG, JPG или WebP.")
        elif len(avatar_bytes) > 2 * 1024 * 1024:
            errors.append("Аватар: файл должен быть не больше 2 МБ.")

    db = get_db()
    if not errors and db.execute(
        "SELECT 1 FROM users WHERE (username = ? OR email = ?) AND id != ?",
        (username, email, g.user["id"]),
    ).fetchone():
        errors.append("Это имя или почта уже заняты.")
    if errors:
        for error in errors:
            flash(error, "error")
        return redirect(url_for("settings"))

    avatar_file = g.user["avatar_file"]
    if avatar_bytes and avatar_ext:
        folder = os.path.join(MEDIA_ROOT, "uploads", "avatars")
        os.makedirs(folder, exist_ok=True)
        filename = f"u{g.user['id']}_{secrets.token_hex(6)}.{avatar_ext}"
        with open(os.path.join(folder, filename), "wb") as f:
            f.write(avatar_bytes)
        remove_avatar_file(avatar_file)
        avatar_file = f"uploads/avatars/{filename}"
    elif remove_avatar:
        remove_avatar_file(avatar_file)
        avatar_file = ""

    db.execute(
        "UPDATE users SET username = ?, email = ?, bio = ?, avatar = ?, avatar_file = ? WHERE id = ?",
        (username, email, bio, avatar, avatar_file, g.user["id"]),
    )
    db.commit()
    flash("Профиль обновлён.", "success")
    return redirect(url_for("settings"))


@app.post("/settings/password")
@login_required
def settings_password():
    current = request.form.get("current", "")
    new = request.form.get("new", "")
    confirm = request.form.get("confirm", "")
    if not check_password_hash(g.user["password_hash"], current):
        flash("Текущий пароль указан неверно.", "error")
    elif len(new) < 8:
        flash("Новый пароль должен быть не короче 8 символов.", "error")
    elif new != confirm:
        flash("Новые пароли не совпадают.", "error")
    else:
        db = get_db()
        db.execute("UPDATE users SET password_hash = ? WHERE id = ?",
                   (generate_password_hash(new), g.user["id"]))
        db.commit()
        flash("Пароль изменён.", "success")
    return redirect(url_for("settings"))


# --------------------------------------------------------------------------
# Открытия, уведомления, обратная связь
# --------------------------------------------------------------------------
@app.route("/discoveries")
def discoveries():
    db = get_db()
    personal = []
    if g.user:
        favorite_genres = db.execute(
            """SELECT a.genre, COUNT(*) AS weight FROM (
                 SELECT item_type, item_id FROM favorites WHERE user_id = ?
                 UNION ALL
                 SELECT item_type, item_id FROM ratings WHERE user_id = ?
               ) x JOIN albums a ON a.id = x.item_id AND x.item_type = 'album'
              GROUP BY a.genre ORDER BY weight DESC LIMIT 3""",
            (g.user["id"], g.user["id"]),
        ).fetchall()
        genres = [row["genre"] for row in favorite_genres]
        if genres:
            placeholders = ",".join("?" for _ in genres)
            personal = [
                item_from_row("album", row)
                for row in album_card_query(
                    f"""WHERE a.genre IN ({placeholders})
                        AND a.id NOT IN (SELECT item_id FROM ratings WHERE user_id = ? AND item_type = 'album')
                        AND a.id NOT IN (SELECT item_id FROM favorites WHERE user_id = ? AND item_type = 'album')""",
                    (*genres, g.user["id"], g.user["id"]),
                    limit=4,
                )
            ]
    if not personal:
        personal = [item_from_row("album", row) for row in album_card_query(limit=4)]

    gems = [
        item_from_row("album", row)
        for row in album_card_query(
            """WHERE (SELECT COUNT(*) FROM ratings r WHERE r.item_type='album' AND r.item_id=a.id) BETWEEN 1 AND 4
               AND (SELECT AVG(score) FROM ratings r WHERE r.item_type='album' AND r.item_id=a.id) >= 7.5""",
            order="""(SELECT AVG(score) FROM ratings r WHERE r.item_type='album' AND r.item_id=a.id) DESC""",
            limit=3,
        )
    ]
    new_voices = [
        item_from_row("album", row)
        for row in album_card_query(
            """WHERE a.artist_id IN (SELECT artist_id FROM albums GROUP BY artist_id HAVING COUNT(*) = 1)""",
            order="a.year DESC", limit=3,
        )
    ]
    random_pick = album_card_query(order="RANDOM()", limit=1)
    return render_template(
        "discoveries.html", personal=personal, gems=gems, new_voices=new_voices,
        random_pick=item_from_row("album", random_pick[0]) if random_pick else None,
    )


@app.route("/notifications")
@login_required
def notifications():
    rows = get_db().execute(
        "SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC LIMIT 100",
        (g.user["id"],),
    ).fetchall()
    return render_template("notifications.html", notifications=rows)


@app.post("/notifications/read")
@login_required
def notifications_read():
    db = get_db()
    db.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (g.user["id"],))
    db.commit()
    flash("Все уведомления прочитаны.", "info")
    return redirect(url_for("notifications"))


@app.route("/notifications/<int:notification_id>")
@login_required
def notification_open(notification_id):
    db = get_db()
    row = db.execute(
        "SELECT * FROM notifications WHERE id = ? AND user_id = ?",
        (notification_id, g.user["id"]),
    ).fetchone()
    if row is None:
        abort(404)
    db.execute("UPDATE notifications SET is_read = 1 WHERE id = ?", (notification_id,))
    db.commit()
    target = row["link"] or url_for("notifications")
    if not target.startswith("/") or target.startswith("//"):
        target = url_for("notifications")
    return redirect(target)


@app.post("/report/<item_type>/<int:item_id>")
@login_required
def report_item(item_type, item_id):
    item = get_item(item_type, item_id) if item_type in ITEM_TYPES else None
    if item is None:
        abort(404)
    message = request.form.get("message", "").strip()
    if not (5 <= len(message) <= 2000):
        flash("Опишите ошибку: от 5 до 2000 символов.", "error")
        return redirect(item["url"] + "#report")
    db = get_db()
    db.execute(
        "INSERT INTO feedback (user_id, name, email, subject, message) VALUES (?, ?, ?, ?, ?)",
        (g.user["id"], g.user["username"], g.user["email"],
         f"Ошибка в информации: {item['title']}", f"{item['url']}\n\n{message}"),
    )
    db.commit()
    flash("Спасибо! Сообщение об ошибке отправлено.", "success")
    return redirect(item["url"] + "#report")


@app.route("/feedback", methods=["GET", "POST"])
def feedback():
    form = {
        "name": g.user["username"] if g.user else "",
        "email": g.user["email"] if g.user else "",
        "subject": "",
        "message": "",
    }
    if request.method == "POST":
        form.update({key: request.form.get(key, "").strip() for key in form})
        errors = []
        if not form["name"]:
            errors.append("Укажите имя.")
        if "@" not in form["email"] or "." not in form["email"].split("@")[-1]:
            errors.append("Укажите корректную почту.")
        if not (3 <= len(form["subject"]) <= 140):
            errors.append("Тема: от 3 до 140 символов.")
        if not (10 <= len(form["message"]) <= 5000):
            errors.append("Сообщение: от 10 до 5000 символов.")
        if errors:
            for error in errors:
                flash(error, "error")
        else:
            db = get_db()
            db.execute(
                "INSERT INTO feedback (user_id, name, email, subject, message) VALUES (?, ?, ?, ?, ?)",
                (g.user["id"] if g.user else None, form["name"], form["email"],
                 form["subject"], form["message"]),
            )
            db.commit()
            flash("Спасибо! Сообщение отправлено — мы прочитаем его.", "success")
            return redirect(url_for("feedback"))
    return render_template("feedback.html", form=form)


# --------------------------------------------------------------------------
# Ошибки
# --------------------------------------------------------------------------
@app.errorhandler(400)
def bad_request(error):
    return render_template("error.html", code=400,
                           title="Некорректный запрос",
                           message=getattr(error, "description", "Проверьте введённые данные.")), 400


@app.errorhandler(404)
def not_found(error):
    return render_template("error.html", code=404,
                           title="Страница не найдена",
                           message="Похоже, эта запись ещё не выпущена."), 404


@app.errorhandler(413)
def too_large(error):
    return render_template("error.html", code=413,
                           title="Слишком большой запрос",
                           message="Размер отправленных данных превышает допустимый."), 413


@app.errorhandler(500)
def server_error(error):
    return render_template("error.html", code=500,
                           title="Что-то пошло не так",
                           message="Внутренняя ошибка сервера. Попробуйте ещё раз."), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
