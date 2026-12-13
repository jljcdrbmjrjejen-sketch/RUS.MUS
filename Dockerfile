FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем только файлы «Резонанса», не задевая случайно загруженные проекты.
COPY app.py audio.py db.py manage.py music_search.py rap_catalog.py schema.sql seed.py wsgi.py ./
COPY templates ./templates
COPY static/css ./static/css
COPY static/js ./static/js
COPY static/favicon.svg ./static/

RUN mkdir -p /app/data /app/static/uploads /app/media/audio

ENV RESONANCE_ENV=production
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/', timeout=3)"

CMD ["waitress-serve", "--host=0.0.0.0", "--port=8000", "--threads=8", "wsgi:app"]
