"""Реальные рэп-исполнители каталога «Резонанса».

Данные о релизах и трек-листах взяты из открытой дискографии MusicBrainz.
Текст рецензий и описания альбомов написаны для демо-наполнения сайта.
"""

RAP_ARTISTS = [
    {
        "name": "Big Baby Tape",
        "genre": "hip-hop",
        "country": "Россия",
        "bio": "Егор Ракитин, известный как Big Baby Tape, — российский рэпер и продюсер из Москвы. Один из самых узнаваемых голосов новой школы трэпа.",
    },
    {
        "name": "Kizaru",
        "genre": "hip-hop",
        "country": "Россия",
        "bio": "Kizaru (Олег Нечипоренко) — рэпер из Санкт-Петербурга, один из пионеров российской трэп-сцены.",
    },
    {
        "name": "OG Buda",
        "genre": "hip-hop",
        "country": "Россия",
        "bio": "OG Buda — рэпер из Тюмени, один из ярких представителей новой российской рэп-сцены.",
    },
    {
        "name": "Aarne",
        "genre": "hip-hop",
        "country": "Россия",
        "bio": "Aarne — продюсер и рэпер, один из ключевых битмейкеров современной российской сцены.",
    },
]

RAP_REVIEWS = [
    (1, 0, 9, "Дракон, который вырос",
     "Dragonborn звучит как манифест, а не как дебют. Двадцать три трека могли бы рассыпаться, но здесь есть сквозной ритм и очень внятная подача: Big Baby Tape не пытается быть кем-то ещё. Особенно хороши «Hokage» и «1000 Shells» — в них слышно, как артист играет с паузой, а не просто читает поверх бита.\n\nЧерез годы альбом не потерял энергии. Это редкий случай, когда дебют оказывается документом эпохи.", 8),
    (0, 1, 8, "Золотая полка трэпа",
     "BANDANA I — пластинка, которую можно включить целиком и не переставлять треки. Плотный продакшн, короткие куплеты, ни одного лишнего припева. «Mama Makusa» и «Ride or Die» показывают, что Big Baby Tape умеет быть не только громким, но и внимательным к деталям.\n\nНе революция, но очень качественная работа с формой.", 5),
    (2, 2, 7, "Долгая VARSKVA",
     "VARSKVA идёт почти час и иногда теряет темп: середина провисает, и несколько треков сливаются. Но когда альбом попадает в свой ритм — например, на «Mama Don’t Cry» и «Lyfe» — он становится очень личным. Это не парад хитов, а скорее длинная запись настроения.\n\nХорошо для вечера, когда хочется не выбирать, а слушать.", 3),
    (3, 4, 8, "Кармагеддон, который держит",
     "Karmageddon не пытается удивить структурой: это классический трэп-альбом с длинными куплетами и мрачными битами. Но Kizaru умеет держать интонацию, и к «Исповеди» начинаешь понимать, что слушал не набор треков, а один длинный монолог.\n\n«Deep End» и «Держу район» — лучшие точки пластинки.", 6),
    (2, 5, 8, "Район как жанр",
     "ОПГ СИТИ интересен не отдельными хитами, а общей атмосферой: двор, друзья, длинные вечера. OG Buda не пытается звучать старше, чем есть, и именно это подкупает. Голос часто ближе к разговору, чем к чтению.\n\nК середине альбом становится длинноватым, но «Кумир» и «Выше облаков» возвращают внимание.", 4),
    (1, 6, 7, "Язык бита",
     "AA LANGUAGE 2 звучит как продюсерский альбом в лучшем смысле: Aarne строит пространство, а гости в него вписываются. Не все треки равны, но «Haunted House» и «City Boy Life» показывают, как много значит плотность звука.\n\nНе хватает чуть большего разнообразия ближе к финалу, но для знакомства с артистом — отличная точка входа.", 2),
]

RAP_ALBUMS = [
    {
        "artist": 1,
        "title": "Dragonborn",
        "year": 2018,
        "genre": "trap",
        "cover": "noir",
        "description": "Полноформатный дебют: двадцать три трека, плотные биты и уверенный поток. Альбом, с которым Big Baby Tape вошёл в новую школу российского трэпа.",
        "tracks": [
            ("DB Intro", 65), ("Dragonborn", 189), ("ACAB", 130), ("Benzo Gang Money", 159),
            ("Wasabi", 175), ("Project X", 108), ("Vampire Type Bitch", 190), ("Blast!", 117),
            ("Boyz from the Hood", 183), ("Hokage", 173), ("1000 Shells", 190),
            ("Cream Soda", 196), ("98 Flow", 236), ("Hot Wigga", 129), ("Flip Phone Twerk", 140),
            ("MILF", 167), ("Konichiwa", 178), ("Gucci Kandelaki 2016", 133), ("Hadouken!", 219),
            ("Gimme the Loot", 140), ("Coldfront", 129), ("Hard 2 Kill", 180), ("DB Outro", 97),
        ],
    },
    {
        "artist": 1,
        "title": "BANDANA I",
        "year": 2021,
        "genre": "trap",
        "cover": "gold",
        "description": "Четырнадцать треков без лишних пауз: плотные биты, уверенные куплеты и припевы, которые остаются в голове с первого раза.",
        "tracks": [
            ("99 Problems", 159), ("So Icy Nihao", 153), ("Big Tymers", 191), ("Dirrt", 162),
            ("Ladidadida", 121), ("Million", 135), ("5 Nights Crazy", 139), ("Errbody Sleeping", 164),
            ("Mama Makusa", 173), ("Bandana", 151), ("Slip & Slide", 115), ("Andrew Story", 192),
            ("Bon Voyage", 135), ("Ride or Die", 184),
        ],
    },
    {
        "artist": 1,
        "title": "VARSKVA",
        "year": 2023,
        "genre": "trap",
        "cover": "crimson",
        "description": "Длинная пластинка о Москве, скорости и памяти. Девятнадцать треков, в которых трэп соседствует с почти лиричными отступлениями.",
        "tracks": [
            ("Dying 2 Live", 162), ("Lo Siento", 158), ("Keys to the City", 165), ("Twerkaa", 174),
            ("4x4", 194), ("Benzomageddon", 162), ("Wake And Bake", 144), ("Bentayga", 136),
            ("Passengers & Pilots", 132), ("4 Da Game", 178), ("Last Summer", 160),
            ("Dirty Bidness", 119), ("On Gang", 186), ("RIP Trappa", 153),
            ("Mama Don’t Cry", 218), ("Baller", 181), ("M11", 157), ("Dayang", 167), ("Lyfe", 163),
        ],
    },
    {
        "artist": 1,
        "title": "PEEKABOO",
        "year": 2024,
        "genre": "trap",
        "cover": "violet",
        "description": "Пятнадцать треков, собранных как один длинный сет: трэп, панчлайны и неожиданно тихие интерлюдии. Один из самых цельных релизов артиста.",
        "tracks": [
            ("Training Day", 134), ("Coldest Man", 139), ("MJ Flow", 158), ("Not Obama", 144),
            ("Da Law", 152), ("BFF Interlude", 69), ("Supersonic", 164), ("Ameli", 179),
            ("EDM", 163), ("Closer", 122), ("Taz Muzik", 163), ("FREESOSA", 166),
            ("Круг", 219), ("Four Seasons", 143), ("AAutro", 107),
        ],
    },
    {
        "artist": 2,
        "title": "Karmageddon",
        "year": 2019,
        "genre": "trap",
        "cover": "azure",
        "description": "Пятнадцать треков о районе, скорости и цене успеха. Kizaru читает ровно и холодно, а продакшн делает ставку на тяжёлый бас и тревожные мелодии.",
        "tracks": [
            ("Дежавю", 174), ("Top Dog", 140), ("Водопад", 175), ("Держу район", 225),
            ("Все что угодно", 143), ("MONEY LONG", 135), ("Deep End", 273), ("Сим салабим", 208),
            ("Smooth Operator", 138), ("Психопат-лунатик", 177), ("Я сделал это", 181),
            ("Еще одна ночь", 174), ("Cinderella", 218), ("На мне детка", 193), ("Исповедь", 196),
        ],
    },
    {
        "artist": 3,
        "title": "ОПГ СИТИ",
        "year": 2019,
        "genre": "trap",
        "cover": "steel",
        "description": "Двадцать три трека о Тюмени, улице и взрослении. OG Buda сочетает тяжёлые биты с почти дневниковой интонацией.",
        "tracks": [
            ("Вверх вниз", 216), ("Джефф Харди", 153), ("Бандит", 193), ("Всё равно", 204),
            ("Подсадил", 161), ("Больно", 163), ("Кумир", 261), ("На трапе", 250),
            ("Выше облаков", 278), ("ОПГ сити", 217), ("Кровосток", 140), ("МОБ", 246),
            ("Лил мами", 139), ("Зомби", 166), ("Откровения", 215), ("Печеньки", 152),
            ("Начало", 127), ("Стрипуха", 168), ("Секси", 161), ("Биг бой слайм", 128),
            ("Легенды Зельды", 238), ("Нет, брат", 126), ("Хот бокс", 151),
        ],
    },
    {
        "artist": 4,
        "title": "AA LANGUAGE 2",
        "year": 2023,
        "genre": "trap",
        "cover": "amber",
        "description": "Пятнадцать треков, где биты Aarne важнее жанровых рамок: трэп, дрилл и неожиданные лирические вставки. В записи участвовали Big Baby Tape, Kizaru и другие артисты сцены.",
        "tracks": [
            ("Haunted House", 154), ("Там где я", 152), ("4 Ur Girl", 176), ("Трезво", 146),
            ("Мечты", 110), ("Full House", 133), ("Ice Ice Ice", 127), ("City Boy Life", 147),
            ("С ума", 151), ("Молчать", 168), ("Вместе", 134), ("Клянусь", 126),
            ("Safe", 103), ("Spray", 139), ("Language Outro", 126),
        ],
    },
]

DEMO_USERNAMES = ["ksenia", "dmitry", "anya", "mark"]


def ensure_rap_catalog(db):
    """Идемпотентно добавляет рэп-релизы в уже существующую базу."""
    from datetime import datetime, timedelta, timezone
    import random

    def ago(days):
        moment = datetime.now(timezone.utc) - timedelta(days=days)
        return moment.strftime("%Y-%m-%d %H:%M:%S")

    user_ids = {}
    for row in db.execute("SELECT id, username FROM users").fetchall():
        user_ids[row["username"]] = row["id"]

    artist_ids = {}
    for index, artist in enumerate(RAP_ARTISTS, start=1):
        row = db.execute("SELECT id FROM artists WHERE name = ?", (artist["name"],)).fetchone()
        if row:
            artist_ids[index] = row["id"]
        else:
            cur = db.execute(
                "INSERT INTO artists (name, genre, country, bio) VALUES (?, ?, ?, ?)",
                (artist["name"], artist["genre"], artist["country"], artist["bio"]),
            )
            artist_ids[index] = cur.lastrowid

    rnd = random.Random(31)
    score_pool = [6, 6, 7, 7, 8, 8, 8, 9, 9, 10]

    for album_index, album in enumerate(RAP_ALBUMS):
        artist_id = artist_ids[album["artist"]]
        existing = db.execute(
            "SELECT id FROM albums WHERE artist_id = ? AND title = ?", (artist_id, album["title"])
        ).fetchone()
        if existing:
            continue

        cur = db.execute(
            """INSERT INTO albums (artist_id, title, year, genre, cover, description, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (artist_id, album["title"], album["year"], album["genre"], album["cover"],
             album["description"], ago(rnd.randint(20, 220))),
        )
        album_id = cur.lastrowid
        track_ids = []
        for position, (title, duration) in enumerate(album["tracks"], start=1):
            tcur = db.execute(
                "INSERT INTO tracks (album_id, title, duration, position) VALUES (?, ?, ?, ?)",
                (album_id, title, duration, position),
            )
            track_ids.append(tcur.lastrowid)

        for username in DEMO_USERNAMES:
            user_id = user_ids.get(username)
            if not user_id:
                continue
            db.execute(
                "INSERT OR IGNORE INTO ratings (user_id, item_type, item_id, score, created_at) VALUES (?, 'album', ?, ?, ?)",
                (user_id, album_id, rnd.choice(score_pool), ago(rnd.randint(1, 24))),
            )
            if track_ids:
                db.execute(
                    "INSERT OR IGNORE INTO ratings (user_id, item_type, item_id, score, created_at) VALUES (?, 'track', ?, ?, ?)",
                    (user_id, rnd.choice(track_ids), rnd.choice(score_pool), ago(rnd.randint(1, 18))),
                )

        for review in RAP_REVIEWS:
            if review[1] != album_index:
                continue
            user_index, _, score, title, body, days = review
            username = DEMO_USERNAMES[user_index % len(DEMO_USERNAMES)]
            if user_ids.get(username):
                db.execute(
                    """INSERT INTO reviews (user_id, item_type, item_id, title, body, score, created_at)
                       VALUES (?, 'album', ?, ?, ?, ?, ?)""",
                    (user_ids[username], album_id, title, body, score, ago(days)),
                )

        for user_index, rap_index in [(0, 1), (1, 0), (2, 3), (3, 2), (0, 4), (1, 5), (2, 6)]:
            if rap_index == album_index:
                username = DEMO_USERNAMES[user_index % len(DEMO_USERNAMES)]
                if user_ids.get(username):
                    db.execute(
                        "INSERT OR IGNORE INTO favorites (user_id, item_type, item_id, created_at) VALUES (?, 'album', ?, ?)",
                        (user_ids[username], album_id, ago(rnd.randint(1, 30))),
                    )
