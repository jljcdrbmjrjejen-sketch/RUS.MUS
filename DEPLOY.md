# Публикация «Резонанса» на rezonansmusic.ru

## Текущий статус

- Домен `rezonansmusic.ru` сейчас не имеет DNS-записей и не обслуживается этим сайтом.
- Сайт работает локально на `http://127.0.0.1:5000`.
- Production-конфигурация, Docker-образ и reverse-proxy конфиги подготовлены.
- На этой машине нет доступа к регистратору домена, DNS-панели или хостингу, поэтому
  публичный URL пока не создан.

## Архитектура

Одно Flask-приложение (backend и HTML-интерфейс) под Waitress в Docker.
SQLite хранится на постоянном томе. Reverse proxy Caddy или Nginx принимает запросы
на `https://rezonansmusic.ru` и проксирует их на `127.0.0.1:8000`.

Frontend и backend находятся на одном origin. Отдельного `api.rezonansmusic.ru` нет.

## 1. DNS-записи

Добавьте у регистратора домена `rezonansmusic.ru`:

| Тип | Имя | Значение | TTL | Когда нужна |
|---|---|---|---|---|
| A | `@` | `<ПУБЛИЧНЫЙ_IPV4_СЕРВЕРА>` | 300 | Обязательно |
| CNAME | `www` | `rezonansmusic.ru.` | 300 | Обязательно для www |
| AAAA | `@` | `<ПУБЛИЧНЫЙ_IPV6_СЕРВЕРА>` | 300 | Только если у сервера есть IPv6 |

- `@` означает сам домен `rezonansmusic.ru`.
- Точка в конце `rezonansmusic.ru.` обязательна для CNAME.
- Записи `api`, `app`, `music` не нужны: сайт и API живут на одном домене.
- TXT-запись нужна только если регистратор просит подтвердить владение доменом.
- IP-адрес сервера появится после аренды VPS. Без него точное значение указать нельзя.

Проверка после добавления:

```powershell
Resolve-DnsName rezonansmusic.ru
Resolve-DnsName www.rezonansmusic.ru
```

```bash
dig +short rezonansmusic.ru
dig +short www.rezonansmusic.ru
```

## 2. Подготовка данных к переносу

Остановите локальный сервер и зафиксируйте SQLite WAL:

```powershell
cd C:\Users\klim7\resonance-app
python -c "import sqlite3; db=sqlite3.connect('resonance.db'); db.execute('PRAGMA wal_checkpoint(TRUNCATE)'); db.close()"
```

## 3. VPS + Docker + Caddy (рекомендуется)

Нужен VPS с Ubuntu 24.04 и 1–2 ГБ RAM.

```bash
ssh root@SERVER_IP

apt update
apt install -y nginx certbot python3-certbot-nginx docker.io docker-compose-v2
# Caddy ставится из официального репозитория:
apt install -y debian-keyring debian-archive-keyring apt-transport-https curl
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | tee /etc/apt/sources.list.d/caddy-stable.list
apt update && apt install -y caddy
```

Скопируйте проект с компьютера:

```powershell
scp -r C:\Users\klim7\resonance-app root@SERVER_IP:/opt/resonance
```

Перенесите базу, обложки, аватарки и аудио:

```powershell
ssh root@SERVER_IP "mkdir -p /opt/resonance/data/media/uploads /opt/resonance/data/audio"
scp C:\Users\klim7\resonance-app\resonance.db root@SERVER_IP:/opt/resonance/data/resonance.db
scp -r C:\Users\klim7\resonance-app\static\uploads\* root@SERVER_IP:/opt/resonance/data/media/uploads/
scp -r C:\Users\klim7\resonance-app\media\audio\* root@SERVER_IP:/opt/resonance/data/audio/
```

На сервере:

```bash
cd /opt/resonance
cp .env.example .env
nano .env
# SECRET_KEY=$(openssl rand -hex 32)
# при необходимости ключи поиска площадок
docker compose up -d --build
docker compose logs -f
```

Caddy:

```bash
cp /opt/resonance/deploy/Caddyfile /etc/caddy/Caddyfile
systemctl reload caddy
systemctl status caddy
```

Caddy сам выпустит и будет продлевать сертификат Let's Encrypt, когда DNS уже указывает на сервер.

Firewall:

```bash
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable
```

## 4. Альтернатива: Nginx + Certbot

```bash
apt install -y nginx certbot python3-certbot-nginx
```

Сначала поднимите простой HTTP reverse proxy, затем:

```bash
certbot --nginx -d rezonansmusic.ru -d www.rezonansmusic.ru
```

После выпуска сертификата примените готовый конфиг:

```bash
cp /opt/resonance/deploy/nginx-rezonansmusic.ru.conf /etc/nginx/sites-available/rezonansmusic.ru
ln -s /etc/nginx/sites-available/rezonansmusic.ru /etc/nginx/sites-enabled/
nginx -t && systemctl reload nginx
```

## 5. PaaS (Render, Railway, Fly.io)

1. Создайте Web Service из репозитория или ZIP.
2. Build: `pip install -r requirements.txt`
3. Start: `waitress-serve --host=0.0.0.0 --port=$PORT --threads=8 wsgi:app`
4. Подключите постоянный диск к `/app/data`.
5. Задайте переменные окружения из таблицы ниже.
6. Платформа выдаст HTTPS-домен; при желании подключите `rezonansmusic.ru`.

## 6. Переменные окружения

| Переменная | Значение |
|---|---|
| `SECRET_KEY` | Обязательно в production: `openssl rand -hex 32` |
| `RESONANCE_ENV` | `production` |
| `PUBLIC_BASE_URL` | `https://rezonansmusic.ru` |
| `TRUSTED_HOSTS` | `rezonansmusic.ru,www.rezonansmusic.ru,127.0.0.1,localhost` |
| `DATABASE_PATH` | `/app/data/resonance.db` в Docker |
| `AUDIO_DIR` | `/app/data/audio` в Docker |
| `MEDIA_ROOT` | `/app/data/media` в Docker |
| `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET` | Необязательно, для поиска Spotify |
| `SOUNDCLOUD_CLIENT_ID` | Необязательно |
| `YOUTUBE_API_KEY` | Необязательно, для YouTube Music |
| `YANDEX_MUSIC_TOKEN` | Необязательно |

Секреты храните только в `.env` на сервере. Файл исключён из git и Docker-контекста.

## 7. Проверка HTTPS, DNS и заголовков

```powershell
curl.exe -I http://rezonansmusic.ru
curl.exe -I https://rezonansmusic.ru
curl.exe -I https://www.rezonansmusic.ru
```

Ожидаемо:

- `http://rezonansmusic.ru` → `301 https://rezonansmusic.ru/`
- `https://www.rezonansmusic.ru/...` → `301 https://rezonansmusic.ru/...`
- `https://rezonansmusic.ru` → `200`
- В ответе есть `Strict-Transport-Security`, `Content-Security-Policy`,
  `X-Content-Type-Options: nosniff`.

Проверка сертификата:

```bash
openssl s_client -connect rezonansmusic.ru:443 -servername rezonansmusic.ru
```

## 8. CORS, авторизация и API через домен

- Приложение same-origin: HTML, `/search`, `/audio/<id>`, `/media/...` отдаются с одного
  домена. Заголовок `Access-Control-Allow-Origin` намеренно не добавляется.
- Проверка отсутствия CORS:
  `curl.exe -I -H "Origin: https://evil.example" https://rezonansmusic.ru`
  В ответе не должно быть `Access-Control-Allow-Origin`.
- Сессионные cookie в production: `Secure`, `HttpOnly`, `SameSite=Lax`.
- Формы защищены CSRF-токеном, пароли хранятся только в виде хеша.
- Если появится отдельный frontend на другом домене, нужно будет добавить строгий
  allowlist в CORS, а не `*`.

## 9. Управление

```bash
cd /opt/resonance
docker compose logs -f
docker compose restart
docker compose down
docker compose up -d --build

docker compose exec resonance python manage.py list-users
docker compose exec resonance python manage.py create-user
docker compose exec resonance python manage.py set-password USERNAME
docker compose exec resonance python manage.py delete-demo-users --yes
```

## 10. Резервные копии

```bash
cd /opt/resonance
tar czf backup-$(date +%F).tar.gz data .env
```

Восстановление: распакуйте архив в `/opt/resonance` и перезапустите контейнер.

## 11. Перед публичным запуском

- Удалите демо-аккаунты (`ksenia`, `dmitry`, `anya`, `mark`) или смените им пароли через `manage.py`.
- Задайте случайный `SECRET_KEY`.
- Включите регулярные резервные копии.
- Проверьте, что `.env` не попал в git или публичный архив.
- Учтите: подтверждения почты, капчи, модерации и ролей администратора пока нет.
- SQLite подходит для небольшого сообщества; при высокой нагрузке нужен PostgreSQL.

## Что осталось для реального запуска

Нужны доступ к регистратору домена (или DNS-панели) и сервер/аккаунт хостинга.
После их подключения можно направить DNS на сервер, выпустить сертификат и открыть
`https://rezonansmusic.ru`. Пока домен не зарегистрирован и не направлен на сервер,
сайт по этому адресу не откроется.
