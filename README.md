# Резонанс

Сайт-сообщество для оценки музыки: альбомы и треки, рейтинги 1–10, рецензии,
обсуждения, избранное, история просмотров, достижения и встроенный плеер.

## Возможности

- Регистрация, вход, сессии, CSRF-защита, хеширование паролей.
- Каталог артистов, альбомов и треков с фильтрами по жанру, году и исполнителю.
- Оценки альбомов и треков, средние оценки и распределение.
- Рецензии и комментарии, обсуждения.
- Избранное и история просмотров.
- Чарты за неделю, месяц и всё время.
- Карточки и страницы исполнителей, музыкальные открытия.
- Мини-плеер с очередью, реальными MP3 и синтезированными демо-превью.
- Поиск по внешним площадкам (Apple Music, Deezer и другие при наличии ключей).
- Настройки профиля, загрузка аватарки и собственного аудио к треку.
- Адаптивный интерфейс: чёрный, золотой, белый и серый.

## Стек

- Python 3.12, Flask 3
- SQLite (WAL) и собственные миграции
- Waitress как production WSGI-сервер
- Jinja2, HTML, CSS, ванильный JavaScript
- Docker / Docker Compose

## Быстрый запуск

```powershell
cd resonance-app
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Сайт: http://127.0.0.1:5000

При первом запуске автоматически создаются `resonance.db`, каталог и демо-данные.
Демо-пароль задаётся переменной `DEMO_PASSWORD`; если она не задана, при первом
наполнении генерируется случайный пароль и выводится в консоль один раз.

## Переменные окружения

Скопируйте `.env.example` в `.env` (приложение читает `.env` само):

```powershell
Copy-Item .env.example .env
```

| Переменная | Назначение |
|---|---|
| `SECRET_KEY` | Обязательна в production. Случайная строка: `openssl rand -hex 32` |
| `RESONANCE_ENV` | `production` включает secure-cookie, HTTPS-схему и ProxyFix |
| `PUBLIC_BASE_URL` | Публичный адрес, например `https://rezonansmusic.ru` |
| `TRUSTED_HOSTS` | Через запятую: домены, которые может обслуживать приложение |
| `DATABASE_PATH` | Путь к SQLite-файлу |
| `AUDIO_DIR` | Каталог MP3 |
| `MEDIA_ROOT` | Корень обложек и аватарок (внутри должен быть `uploads/`) |
| `DEMO_PASSWORD` | Пароль демо-аккаунтов при первичном наполнении |
| `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET` | Поиск Spotify |
| `SOUNDCLOUD_CLIENT_ID` | Поиск SoundCloud |
| `YOUTUBE_API_KEY` | Поиск YouTube Music |
| `YANDEX_MUSIC_TOKEN` | Поиск Яндекс Музыки |

Секреты не коммитятся: `.env`, база, загруженные файлы и аудио уже исключены
через `.gitignore` и `.dockerignore`.

## Docker

```bash
cp .env.example .env
# заполните SECRET_KEY
docker compose up -d --build
```

Сайт на http://127.0.0.1:8000. Данные хранятся в каталоге `./data`:
база, аудио и загруженные обложки.

## Деплой на Render

В проекте есть `render.yaml` — если загрузить его в репозиторий, Render предложит
создать сервис через Blueprint.

1. Загрузите проект в GitHub-репозиторий.
2. В Render: **New → Web Service**, подключите репозиторий.
3. Настройки сервиса:
   - Runtime: **Python 3**
   - Build command: `pip install -r requirements.txt`
   - Start command: `waitress-serve --host=0.0.0.0 --port=$PORT --threads=8 wsgi:app`
4. Environment Variables:
   - `SECRET_KEY` — случайная строка (Render может сгенерировать сам)
   - `RESONANCE_ENV=production`
   - `PUBLIC_BASE_URL=https://<ваш-сервис>.onrender.com`
   - `TRUSTED_HOSTS=<ваш-сервис>.onrender.com,127.0.0.1,localhost`
   - `DATABASE_PATH=/var/data/resonance.db`
   - `AUDIO_DIR=/var/data/audio`
   - `MEDIA_ROOT=/var/data/media`
5. Для сохранения данных нужен **persistent disk**, примонтированный в `/var/data`
   (на платных тарифах Render). На бесплатном тарифе диск эфемерный: база и файлы
   сбрасываются при перезапуске, а сервис засыпает при простое.
6. Нажмите **Deploy**. Публичный адрес будет вида `https://<имя>.onrender.com`.

Собственный домен подключается позже по инструкции `DEPLOY.md`.

## Структура

```
app.py              маршруты и логика
audio.py            синтез демо-превью
db.py               SQLite и миграции
seed.py             начальное наполнение
rap_catalog.py      рэп-каталог
music_search.py     поиск по внешним площадкам
schema.sql          схема БД
wsgi.py             WSGI-точка входа
manage.py           управление пользователями
Dockerfile          production-образ
docker-compose.yml  запуск с постоянным томом
deploy/             Caddy и Nginx конфиги
DEPLOY.md           публикация, DNS, HTTPS, домен
templates/          Jinja2-шаблоны
static/             CSS, JS, favicon
media/audio/        реальные MP3 (не коммитятся)
```

## Управление пользователями

```bash
python manage.py list-users
python manage.py create-user
python manage.py set-password USERNAME
python manage.py delete-demo-users --yes
```

## Безопасность перед публикацией

- Задайте случайный `SECRET_KEY`.
- Удалите демо-аккаунты или смените им пароли.
- Используйте HTTPS (Caddy или Nginx + Let's Encrypt).
- Делайте резервные копии `data/`.
- Помните: подтверждения почты, капчи и модерации пока нет.

## Ограничения

- SQLite подходит для небольшого и среднего сообщества; при высокой нагрузке
  нужен PostgreSQL.
- Полные треки с музыкальных площадок не скачиваются: используются локальные
  файлы, демо-превью и ссылки на сервисы.
- Регистрация открыта для всех, поэтому для большого публичного запуска нужны
  антиспам-меры.
