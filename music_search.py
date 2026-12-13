"""Реальный поиск музыки по внешним площадкам.

Apple Music (iTunes Search API) и Deezer работают без ключей.
Spotify, SoundCloud, YouTube Music и Яндекс Музыка подключаются через
переменные окружения. VK Музыка не имеет публичного поискового API.
"""

import base64
import json
import os
import re
import time
import urllib.parse
import urllib.request

USER_AGENT = "Resonance/1.0 (local music community app)"
TIMEOUT = 12
CACHE = {}
CACHE_TTL = 300


def _get_json(url, headers=None, data=None):
    request = urllib.request.Request(
        url, data=data, headers={"User-Agent": USER_AGENT, **(headers or {})}
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return json.loads(response.read().decode("utf-8"))


def _cached(key, func):
    now = time.time()
    hit = CACHE.get(key)
    if hit and hit[0] > now:
        return hit[1]
    value = func()
    CACHE[key] = (now + CACHE_TTL, value)
    return value


def _result(source, source_id, title, artist, album, cover, url, preview="", year=""):
    return {
        "source": source, "source_id": source_id, "title": title or "",
        "artist": artist or "", "album": album or "", "cover": cover or "",
        "url": url or "", "preview": preview or "", "year": year or "",
    }


# --- Apple Music (открытый iTunes Search API) ------------------------------
def _search_apple(query, limit):
    def fetch():
        for country in ("RU", "US"):
            params = {"term": query, "entity": "song", "media": "music",
                      "limit": limit, "country": country}
            data = _get_json("https://itunes.apple.com/search?" + urllib.parse.urlencode(params))
            items = []
            for row in data.get("results", []):
                if row.get("kind") != "song":
                    continue
                cover = (row.get("artworkUrl100") or "").replace("100x100bb", "600x600bb")
                items.append(_result(
                    "Apple Music", "apple", row.get("trackName"), row.get("artistName"),
                    row.get("collectionName"), cover,
                    row.get("trackViewUrl") or row.get("collectionViewUrl", ""),
                    row.get("previewUrl", ""), (row.get("releaseDate") or "")[:4],
                ))
            if items:
                return items
        return []
    return _cached(("apple", query, limit), fetch)


# --- Deezer (открытый API без ключа) ---------------------------------------
def _search_deezer(query, limit):
    def fetch():
        params = {"q": query, "limit": limit}
        data = _get_json("https://api.deezer.com/search?" + urllib.parse.urlencode(params))
        items = []
        for row in data.get("data", []):
            album = row.get("album") or {}
            items.append(_result(
                "Deezer", "deezer", row.get("title"), (row.get("artist") or {}).get("name"),
                album.get("title"), album.get("cover_medium") or album.get("cover_big"),
                row.get("link", ""), row.get("preview", ""),
            ))
        return items
    return _cached(("deezer", query, limit), fetch)


# --- Spotify (Client Credentials) -----------------------------------------
_sp_token = {"value": None, "expires": 0}


def _spotify_token():
    now = time.time()
    if _sp_token["value"] and _sp_token["expires"] > now:
        return _sp_token["value"]
    client_id = os.environ.get("SPOTIFY_CLIENT_ID", "")
    secret = os.environ.get("SPOTIFY_CLIENT_SECRET", "")
    if not client_id or not secret:
        raise RuntimeError("нет ключей")
    auth = base64.b64encode(f"{client_id}:{secret}".encode()).decode()
    data = _get_json(
        "https://accounts.spotify.com/api/token",
        headers={"Authorization": f"Basic {auth}",
                 "Content-Type": "application/x-www-form-urlencoded"},
        data=b"grant_type=client_credentials",
    )
    _sp_token["value"] = data["access_token"]
    _sp_token["expires"] = now + int(data.get("expires_in", 3600)) - 40
    return _sp_token["value"]


def _search_spotify(query, limit):
    token = _spotify_token()
    params = {"q": query, "type": "track", "limit": limit}
    data = _get_json(
        "https://api.spotify.com/v1/search?" + urllib.parse.urlencode(params),
        headers={"Authorization": f"Bearer {token}"},
    )
    items = []
    for row in (data.get("tracks") or {}).get("items", []):
        album = row.get("album") or {}
        images = album.get("images") or []
        items.append(_result(
            "Spotify", "spotify", row.get("name"),
            ", ".join(a.get("name", "") for a in row.get("artists", [])),
            album.get("name"), images[0]["url"] if images else "",
            (row.get("external_urls") or {}).get("spotify", ""),
            row.get("preview_url") or "", (album.get("release_date") or "")[:4],
        ))
    return items


# --- SoundCloud -----------------------------------------------------------
def _search_soundcloud(query, limit):
    client_id = os.environ.get("SOUNDCLOUD_CLIENT_ID", "")
    params = {"q": query, "client_id": client_id, "limit": limit}
    data = _get_json("https://api-v2.soundcloud.com/search/tracks?" + urllib.parse.urlencode(params))
    items = []
    for row in data.get("collection", []):
        cover = row.get("artwork_url") or (row.get("user") or {}).get("avatar_url") or ""
        if cover:
            cover = cover.replace("-large", "-t500x500")
        items.append(_result(
            "SoundCloud", "soundcloud", row.get("title"),
            (row.get("user") or {}).get("username"), "", cover,
            row.get("permalink_url", ""), "",
        ))
    return items


# --- YouTube Music (YouTube Data API) --------------------------------------
def _search_youtube(query, limit):
    api_key = os.environ.get("YOUTUBE_API_KEY", "")
    params = {"part": "snippet", "type": "video", "videoCategoryId": "10",
              "maxResults": limit, "q": query, "key": api_key}
    data = _get_json("https://www.googleapis.com/youtube/v3/search?" + urllib.parse.urlencode(params))
    items = []
    for row in data.get("items", []):
        snippet = row.get("snippet") or {}
        video_id = (row.get("id") or {}).get("videoId")
        if not video_id:
            continue
        thumbs = snippet.get("thumbnails") or {}
        cover = (thumbs.get("high") or thumbs.get("medium") or thumbs.get("default") or {}).get("url", "")
        items.append(_result(
            "YouTube Music", "youtube", snippet.get("title"),
            snippet.get("channelTitle"), "", cover,
            f"https://music.youtube.com/watch?v={video_id}", "",
        ))
    return items


# --- Яндекс Музыка (токен) --------------------------------------------------
def _search_yandex(query, limit):
    token = os.environ.get("YANDEX_MUSIC_TOKEN", "")
    params = {"text": query, "type": "all", "page": "0"}
    data = _get_json(
        "https://api.music.yandex.net/search?" + urllib.parse.urlencode(params),
        headers={"Authorization": f"OAuth {token}"},
    )
    items = []
    result = data.get("result") or {}
    for row in ((result.get("tracks") or {}).get("results") or [])[:limit]:
        albums = row.get("albums") or []
        cover = ""
        if albums:
            uri = albums[0].get("coverUri") or ""
            if uri:
                uri = uri.replace("%%", "400x400")
                cover = uri if uri.startswith("http") else "https://" + uri
        artists = ", ".join(a.get("name", "") for a in row.get("artists", []))
        items.append(_result(
            "Яндекс Музыка", "yandex", row.get("title"), artists,
            albums[0].get("title") if albums else "", cover,
            f"https://music.yandex.ru/track/{row.get('id')}", "",
        ))
    return items


# --- Реестр площадок --------------------------------------------------------
def _has_env(*names):
    return all(os.environ.get(name) for name in names)


PROVIDERS = [
    {"id": "apple", "name": "Apple Music", "search": _search_apple,
     "configured": lambda: True, "hint": "Открытый поиск каталога"},
    {"id": "deezer", "name": "Deezer", "search": _search_deezer,
     "configured": lambda: True, "hint": "Открытый API"},
    {"id": "spotify", "name": "Spotify", "search": _search_spotify,
     "configured": lambda: _has_env("SPOTIFY_CLIENT_ID", "SPOTIFY_CLIENT_SECRET"),
     "hint": "Нужны SPOTIFY_CLIENT_ID и SPOTIFY_CLIENT_SECRET"},
    {"id": "soundcloud", "name": "SoundCloud", "search": _search_soundcloud,
     "configured": lambda: _has_env("SOUNDCLOUD_CLIENT_ID"),
     "hint": "Нужен SOUNDCLOUD_CLIENT_ID"},
    {"id": "youtube", "name": "YouTube Music", "search": _search_youtube,
     "configured": lambda: _has_env("YOUTUBE_API_KEY"),
     "hint": "Нужен YOUTUBE_API_KEY"},
    {"id": "yandex", "name": "Яндекс Музыка", "search": _search_yandex,
     "configured": lambda: _has_env("YANDEX_MUSIC_TOKEN"),
     "hint": "Нужен YANDEX_MUSIC_TOKEN"},
    {"id": "vk", "name": "VK Музыка", "search": None,
     "configured": lambda: False, "hint": "Нет публичного API поиска"},
]


def provider_status():
    return [
        {"id": p["id"], "name": p["name"], "ok": bool(p["configured"]()),
         "count": 0, "note": p["hint"], "selected": False}
        for p in PROVIDERS
    ]


def search_music(query, source=None, limit=8):
    """Ищет по площадкам и возвращает (результаты, статусы площадок)."""
    results = []
    statuses = []
    for provider in PROVIDERS:
        configured = bool(provider["configured"]())
        selected = not source or provider["id"] == source
        if not selected:
            statuses.append({"id": provider["id"], "name": provider["name"],
                             "ok": configured, "count": 0,
                             "note": provider["hint"] if not configured else "",
                             "selected": False})
            continue
        if not configured or provider["search"] is None:
            statuses.append({"id": provider["id"], "name": provider["name"],
                             "ok": False, "count": 0, "note": provider["hint"],
                             "selected": True})
            continue
        try:
            items = provider["search"](query, limit)
            results.extend(items)
            statuses.append({"id": provider["id"], "name": provider["name"],
                             "ok": True, "count": len(items), "note": "",
                             "selected": True})
        except Exception:  # noqa: BLE001
            statuses.append({"id": provider["id"], "name": provider["name"],
                             "ok": False, "count": 0, "note": "Сервис не ответил",
                             "selected": True})

    # Чередуем площадки, чтобы результаты не шли одним блоком.
    by_source = {}
    for item in results:
        by_source.setdefault(item["source_id"], []).append(item)
    ordered = []
    while any(by_source.values()):
        for key in list(by_source):
            if by_source[key]:
                ordered.append(by_source[key].pop(0))

    # Объединяем один и тот же трек с разных площадок в одну карточку.
    def track_key(item):
        title = re.sub(r"\s*[\(\[][^)\]]*(feat|remix|remaster|version|live|edit)[^)\]]*[\)\]]",
                       "", item["title"], flags=re.IGNORECASE)
        artist = re.split(r",|&|\bfeat\.?\b|\bft\.?\b", item["artist"], maxsplit=1)[0]
        clean = lambda value: re.sub(r"[^0-9a-zа-яё]+", " ", value.lower()).strip()  # noqa: E731
        return clean(title), clean(artist)

    merged = {}
    for item in ordered:
        key = track_key(item)
        group = merged.get(key)
        if group is None:
            group = {
                "title": item["title"], "artist": item["artist"], "album": item["album"],
                "cover": item["cover"], "year": item["year"], "preview": item["preview"],
                "links": [],
            }
            merged[key] = group
        if not group["cover"] and item["cover"]:
            group["cover"] = item["cover"]
        if not group["preview"] and item["preview"]:
            group["preview"] = item["preview"]
        if not group["album"] and item["album"]:
            group["album"] = item["album"]
        if not group["year"] and item["year"]:
            group["year"] = item["year"]
        if item["url"] and all(link["source"] != item["source"] for link in group["links"]):
            group["links"].append({
                "source": item["source"], "source_id": item["source_id"],
                "url": item["url"], "preview": item["preview"],
            })
    return list(merged.values()), statuses
