"""Демо-наполнение каталога «Резонанса»."""

import os
import random
import secrets
from datetime import datetime, timedelta, timezone

from werkzeug.security import generate_password_hash

from rap_catalog import RAP_ALBUMS, RAP_ARTISTS, RAP_REVIEWS

# Пароль демо-аккаунтов задаётся окружением; иначе генерируется случайный.
DEMO_PASSWORD = os.environ.get("DEMO_PASSWORD", "")
# Вымышленные артисты отключены: в каталоге остаются только реальные исполнители.
SEED_FICTIONAL = False


def _ago(days: int, hours: int = 0) -> str:
    moment = datetime.now(timezone.utc) - timedelta(days=days, hours=hours)
    return moment.strftime("%Y-%m-%d %H:%M:%S")


ARTISTS = [
    ("Мира Вейс", "dream pop", "Россия", "Певица, продюсер и автор песен из Петербурга. Собирает музыку из шёпота, аналоговых синтезаторов и звуков города."),
    ("Архив Ночного Города", "post-punk", "Россия", "Трио из Екатеринбурга. Играет холодный пост-панк о бетоне, метро и неоновых вывесках."),
    ("Lumen Field", "ambient", "Исландия", "Электронный проект композитора Хельги Сноррасона. Музыка для горизонтов, аэропортов и долгих дорог."),
    ("Квартет Севера", "jazz", "Россия", "Джазовый квартет из Мурманска. Длинные соло, внимание к тишине и полярная ночь в качестве соавтора."),
    ("Соль и Пепел", "folk", "Россия", "Фолк-ансамбль, собирающий песни северных деревень и пересказывающий их на новый лад."),
    ("NØVA", "synthpop", "Германия", "Дуэт из Берлина. Большие припевы, неоновые арпеджио и немного светлой грусти."),
    ("Тимур Астахов", "hip-hop", "Казахстан", "Рэпер и продюсер из Алматы. Пишет о возвращении домой, памяти и третьем береге."),
    ("Элизия", "neoclassical", "Россия", "Композитор и пианистка. Неоклассика для фортепиано и струнного трио."),
    ("Гриша Полынь", "indie rock", "Россия", "Гитарный проект из гаража. Честно, громко и с надеждой."),
    ("Sauda", "soul", "Бразилия", "Певица из Салвадора. Тёплый соул с бразильским привкусом, гитарами и перкуссией."),
]

ALBUMS = [
    dict(
        artist=1, title="Тихий свет", year=2024, genre="dream pop", cover="gold",
        description="Второй альбом Миры Вейс: медленные дрим-поп полотна о городе после дождя, тёплый аналоговый синтезатор и голос на грани шёпота.",
        tracks=[("Тихий свет", 252), ("Пыль на пластинке", 218), ("Северный ветер", 241), ("Между строк", 199), ("Медленное утро", 267), ("После дождя", 232)],
    ),
    dict(
        artist=1, title="Полутона", year=2022, genre="dream pop", cover="rose",
        description="Дебютная пластинка, собранная из домашних записей 2020–2022: лоу-фай, полевые записи и очень личные тексты.",
        tracks=[("Полутона", 205), ("Домашние записи", 187), ("Окна напротив", 221), ("Тише", 176), ("Снег в июле", 240)],
    ),
    dict(
        artist=2, title="Неоновые письма", year=2025, genre="post-punk", cover="azure",
        description="Холодный пост-панк о позднем метро, бетонных дворах и неоновых вывесках. Бас ведёт, гитара режет, голос читает письма.",
        tracks=[("Письмо первое", 198), ("Неон", 214), ("Бетонный двор", 231), ("Последний поезд", 256), ("Письмо последнее", 289)],
    ),
    dict(
        artist=3, title="Glass Horizon", year=2023, genre="ambient", cover="emerald",
        description="Эмбиент-сюита для ранних рейсов: стеклянные пэды, далёкие колокола и ощущение бесконечного горизонта.",
        tracks=[("Departure", 312), ("Glass Horizon", 348), ("Low Clouds", 276), ("Aurora Window", 301), ("Return", 334)],
    ),
    dict(
        artist=3, title="Slow Signals", year=2025, genre="electronic", cover="noir",
        description="Медленные электронные сигналы, записанные на заброшенной радиостанции. Для тихих вечеров и долгих дорог.",
        tracks=[("Signal One", 264), ("Static Bloom", 288), ("Night Radio", 320), ("Interference", 241), ("Signal Two", 356)],
    ),
    dict(
        artist=4, title="Белые ночи", year=2021, genre="jazz", cover="copper",
        description="Живая запись квартета Севера: джаз, который не спешит, с длинными соло и вниманием к тишине между нотами.",
        tracks=[("Белые ночи", 421), ("Ночь без конца", 388), ("Разговор", 354), ("Рассвет", 466)],
    ),
    dict(
        artist=5, title="Корни", year=2024, genre="folk", cover="crimson",
        description="Фолк-путешествие по деревням севера: гусли, хор, скрипка и песни, которые старше нас.",
        tracks=[("Корни", 243), ("Песня северной деревни", 278), ("Мать-земля", 214), ("Веретено", 196), ("Возвращение", 261)],
    ),
    dict(
        artist=6, title="Afterglow", year=2025, genre="synthpop", cover="violet",
        description="Синтпоп для последнего танца: неоновые арпеджио, большие припевы и немного светлой грусти.",
        tracks=[("Afterglow", 198), ("Neon Dance", 214), ("Last Train Home", 226), ("Fever", 189), ("Stay", 243)],
    ),
    dict(
        artist=7, title="Третий берег", year=2023, genre="hip-hop", cover="steel",
        description="Альбом о возвращении домой: рваные биты, виолончель и очень точные тексты.",
        tracks=[("Третий берег", 203), ("Дом", 188), ("Виолончель", 221), ("Между городами", 196), ("Возвращение", 247)],
    ),
    dict(
        artist=8, title="Реквием по утру", year=2022, genre="neoclassical", cover="pearl",
        description="Неоклассика для фортепиано и струнного трио: тихий реквием по тому, что не случилось.",
        tracks=[("Прелюдия", 214), ("Реквием", 356), ("Утро, которого нет", 298), ("Струны памяти", 267), ("Тишина", 324)],
    ),
    dict(
        artist=9, title="Сорняки", year=2025, genre="indie rock", cover="forest",
        description="Гитарный инди-рок, записанный за неделю в гараже: честно, громко и с надеждой.",
        tracks=[("Сорняки", 187), ("Гараж", 203), ("Лето кончилось", 216), ("Надежда", 194), ("Громче", 228)],
    ),
    dict(
        artist=10, title="Maré", year=2024, genre="soul", cover="amber",
        description="Тёплый соул с бразильским привкусом: гитары, перкуссия и голос, который обнимает.",
        tracks=[("Maré", 214), ("Sol", 198), ("Noite", 236), ("Saudade", 247), ("Mar Aberto", 263)],
    ),
]

USERS = [
    ("ksenia", "ksenia@example.com", "gold", "Слушаю всё, что резонирует. Особенно люблю дрим-поп и неоклассику."),
    ("dmitry", "dmitry@example.com", "azure", "Пост-панк, джаз и длинные прогулки по городу."),
    ("anya", "anya@example.com", "emerald", "Эмбиент для работы, соул для вечера, фолк для зимы."),
    ("mark", "mark@example.com", "copper", "Коллекционирую пластинки и мнения о них."),
]

REVIEWS = [
    (0, "album", 1, 9, "Тихий свет, который остаётся",
     "Мира Вейс умеет сделать так, что альбом не начинается, а просто оказывается вокруг тебя. «Тихий свет» — это шесть песен, каждая из которых могла бы быть колыбельной для взрослых. Особенно хороша «Медленное утро»: там почти ничего не происходит, и именно поэтому хочется слушать снова.\n\nПластинка не пытается удивить. Она пытается остаться. И у неё получается.", 9),
    (1, "album", 3, 8, "Письма из бетонного города",
     "Архив Ночного Города записали альбом, в котором бас важнее голоса. «Неоновые письма» звучат как документальная хроника позднего метро: холодно, точно, без лишнего пафоса. Гитара здесь не солирует, а режет пространство, оставляя место для текста.\n\nК финальному «Письму последнему» понимаешь, что слушал не альбом, а чью-то переписку, которую не должны были найти. Сильная работа.", 8),
    (2, "album", 4, 10, "Музыка для горизонта",
     "Glass Horizon — редкий случай, когда эмбиент не фон, а полноценное высказывание. Lumen Field строит пространство из стеклянных пэдов и далёких колоколов, и в этом пространстве есть направление. «Aurora Window» — лучший трек: там появляется свет, которого не было в начале.\n\nСлушать целиком, в наушниках, лучше рано утром. Оценка без колебаний.", 10),
    (3, "album", 6, 9, "Джаз, который умеет молчать",
     "Живая запись «Белых ночей» ценна не виртуозностью (хотя её хватает), а паузами. Квартет Севера не боится оставить такт пустым, и именно в этих пустотах появляется Мурманск: холодный, длинный, свой.\n\n«Рассвет» идёт почти восемь минут и не провисает ни на секунду. Одна из лучших джазовых записей последних лет.", 9),
    (0, "album", 8, 7, "Свет после танца",
     "Afterglow сделан по всем законам большого синтпопа: арпеджио, припев, ещё один припев. В первые три трека это работает отлично, но к «Stay» формула начинает уставать. Спасает голос: в нём больше грусти, чем в аранжировке.\n\nХороший альбом для последнего танца. Не больше, но и не меньше.", 7),
    (1, "album", 10, 8, "Реквием без пафоса",
     "Элизия не давит на жалость. «Реквием по утру» собран из простых фортепианных фраз и очень осторожных струнных, и именно сдержанность делает его сильным. Заглавный трек длинный, но не тяжёлый: он скорее отпускает, чем держит.\n\nМузыка для тех, кто уже пережил, а не для тех, кто ещё хочет переживать. В этом её достоинство.", 8),
    (2, "track", None, 9, "«Пыль на пластинке»: маленький шедевр",
     "Если выбирать один трек с «Тихого света», я выберу этот. Здесь есть и шум винила, и почти джазовая фраза фортепиано, и голос, который вдруг становится ближе, чем ожидаешь. Три с половиной минуты, а ощущение целого вечера.\n\nОтдельно спасибо за то, как трек заканчивается: не обрывом, а выдохом.", 9),
    (3, "album", 11, 6, "Сорняки пробиваются",
     "Гаражный инди-рок честный, но неровный. «Сорняки» и «Лето кончилось» цепляют энергией, а середина альбома сливается в один длинный припев. Тексты местами очень хорошие, местами слишком прямые.\n\nТем не менее это альбом, который приятно слушать громко и не думать. Иногда именно это и нужно.", 6),
    (0, "album", 12, 8, "Тёплый Maré",
     "Sauda записала альбом, который звучит как вечер у океана, даже если за окном минус двадцать. Перкуссия дышит, гитары не спешат, голос обнимает. «Saudade» здесь центральный трек: в нём больше воздуха, чем в остальных, и это правильный воздух.\n\nНе хватает только смелости: иногда хочется, чтобы группа рискнула чуть больше. Но и так очень тепло.", 8),
    (1, "album", 5, 7, "Сигналы из ниоткуда",
     "Slow Signals приятно слушать как фон, но альбом заслуживает большего. Во второй половине, когда шум становится плотнее, появляется настоящая глубина. «Night Radio» мог бы быть саундтреком к фильму, которого ещё не сняли.\n\nНе хватает контраста между треками. Но для тихого вечера — отлично.", 7),
]

COMMENTS = [
    (0, 1, "Согласен, альбом хочется слушать целиком, без перестановок. Особенно «Между строк».", 5),
    (0, 2, "«Медленное утро» — моя личная терапия. Спасибо за текст.", 4),
    (1, 3, "Бас действительно ведёт весь альбом. Отличный разбор.", 2),
    (2, 0, "После этого текста пошла слушать заново. «Aurora Window» теперь в любимых.", 1),
]

THREADS = [
    (0, "Что слушаете в декабре?",
     "Собираю плейлист на декабрь: хочется чего-то тихого, но не сонного. Что у вас в ушах в этом месяце?",
     [1, "У меня сейчас на повторе BANDANA I — идеально под снег за окном.", 4],
     [2, "PEEKABOO и новый Big Baby Tape. Один для работы, второй для дороги домой.", 3]),
    (1, "Топ-5 альбомов, которые изменили ваш вкус",
     "Не обязательно лучшие. Именно те, после которых вы стали слушать иначе. У меня это были Radiohead, Ник Дрейк, «АукцЫон», Aphex Twin и Седа Мардиросян.",
     [0, "У меня вкус изменили Dragonborn, BANDANA I и почему-то старый альбом Молчат Дома. После них перестала гнаться за громкостью.", 3],
     [3, "У меня список постоянно меняется, но первые места держат «Битая жизнь» и любой ранний Майлз Дэвис.", 2],
     [2, "Очень люблю такие списки: половина альбомов потом становится открытием. Записываю.", 1]),
    (2, "Как вы ставите оценки: за эмоции или за технику?",
     "Заметил, что мои оценки меняются в зависимости от настроения. Иногда ставлю 9 за технику, иногда 4 за то, что не зацепило, хотя сделано безупречно. А вы как?",
     [3, "Стараюсь оценивать альбом как целое: что он делает со мной за 40 минут. Техника интересна, но вторична.", 2],
     [1, "У меня есть правило: если через неделю помню хотя бы одну мелодию — минимум 7. Если нет — не выше 5, каким бы красивым ни было.", 1]),
    (3, "Ищу что-то похожее на Slow Signals",
     "Люблю VARSKVA, но хочу более шумное. Может, у кого-то есть рекомендации в сторону эмбиента с текстурой, а не просто пэдов?",
     [2, "Попробуй PEEKABOO того же артиста, там больше шума. И Библиотеку Бурого, если хочется совсем плотно.", 2],
     [0, "Ещё могу посоветовать старые записи Хироси Ёсимуры и новый Karmageddon Kizaru — не эмбиент, но текстура там потрясающая.", 1]),
]

FAVORITES = [
    (0, "album", 1), (0, "album", 4), (0, "album", 10), (0, "track", 2),
    (1, "album", 3), (1, "album", 5), (1, "album", 9),
    (2, "album", 2), (2, "album", 4), (2, "album", 12),
    (3, "album", 6), (3, "album", 7), (3, "album", 11),
]


def seed_database(db):
    """Заполняет пустую базу демо-каталогом, пользователями и обсуждениями."""
    # Артисты
    if SEED_FICTIONAL:
        for name, genre, country, bio in ARTISTS:
            db.execute(
                "INSERT INTO artists (name, genre, country, bio) VALUES (?, ?, ?, ?)",
                (name, genre, country, bio),
            )
    fictional_artists = len(ARTISTS) if SEED_FICTIONAL else 0
    for artist in RAP_ARTISTS:
        db.execute(
            "INSERT INTO artists (name, genre, country, bio) VALUES (?, ?, ?, ?)",
            (artist["name"], artist["genre"], artist["country"], artist["bio"]),
        )

    # Альбомы и треки: вымышленные (если включены) и реальные рэп-релизы.
    track_ids = {}
    album_sources = [(album, album["artist"]) for album in ALBUMS] if SEED_FICTIONAL else []
    album_sources += [
        (album, fictional_artists + album["artist"]) for album in RAP_ALBUMS
    ]
    for album, artist_id in album_sources:
        cur = db.execute(
            """INSERT INTO albums (artist_id, title, year, genre, cover, description, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (artist_id, album["title"], album["year"], album["genre"],
             album["cover"], album["description"], _ago(random.randint(10, 300))),
        )
        album_id = cur.lastrowid
        for position, (title, duration) in enumerate(album["tracks"], start=1):
            tcur = db.execute(
                "INSERT INTO tracks (album_id, title, duration, position) VALUES (?, ?, ?, ?)",
                (album_id, title, duration, position),
            )
            track_ids[(album_id, position)] = tcur.lastrowid

    # Пользователи
    demo_password = DEMO_PASSWORD or secrets.token_urlsafe(12)
    if not DEMO_PASSWORD:
        print("Демо-аккаунты созданы. Временный пароль:", demo_password)
    for username, email, avatar, bio in USERS:
        db.execute(
            """INSERT INTO users (username, email, password_hash, bio, avatar, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (username, email, generate_password_hash(demo_password), bio, avatar,
             _ago(random.randint(60, 400))),
        )

    # Оценки альбомов
    rnd = random.Random(11)
    score_pool = [5, 6, 6, 7, 7, 7, 8, 8, 8, 9, 9, 10]
    album_offset = len(ALBUMS) if SEED_FICTIONAL else 0
    for album_id in range(1, album_offset + len(RAP_ALBUMS) + 1):
        for user_id in rnd.sample(range(1, 5), k=rnd.randint(2, 4)):
            db.execute(
                "INSERT OR IGNORE INTO ratings (user_id, item_type, item_id, score, created_at) VALUES (?, 'album', ?, ?, ?)",
                (user_id, album_id, rnd.choice(score_pool), _ago(rnd.randint(1, 40))),
            )

    # Оценки треков
    all_track_ids = list(track_ids.values())
    for user_id in range(1, 5):
        for track_id in rnd.sample(all_track_ids, k=6):
            db.execute(
                "INSERT OR IGNORE INTO ratings (user_id, item_type, item_id, score, created_at) VALUES (?, 'track', ?, ?, ?)",
                (user_id, track_id, rnd.choice(score_pool), _ago(rnd.randint(1, 30))),
            )

    # Рецензии на вымышленные релизы (только если они включены)
    if SEED_FICTIONAL:
        for user_index, item_type, album_id, score, title, body, days in REVIEWS:
            item_id = track_ids[(1, 2)] if item_type == "track" else album_id
            db.execute(
                """INSERT INTO reviews (user_id, item_type, item_id, title, body, score, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (user_index + 1, item_type, item_id, title, body, score, _ago(days, 3)),
            )

    # Рецензии на реальные рэп-релизы
    for user_index, rap_index, score, title, body, days in RAP_REVIEWS:
        db.execute(
            """INSERT INTO reviews (user_id, item_type, item_id, title, body, score, created_at)
               VALUES (?, 'album', ?, ?, ?, ?, ?)""",
            (user_index + 1, album_offset + rap_index + 1, title, body, score, _ago(days, 2)),
        )

    # Комментарии к рецензиям
    if SEED_FICTIONAL:
        for user_index, review_index, body, days in COMMENTS:
            db.execute(
                "INSERT INTO review_comments (review_id, user_id, body, created_at) VALUES (?, ?, ?, ?)",
                (review_index + 1, user_index + 1, body, _ago(days, 1)),
            )
            review_author = REVIEWS[review_index][0] + 1
            if review_author != user_index + 1:
                db.execute(
                    "INSERT INTO notifications (user_id, text, link, is_read, created_at) VALUES (?, ?, ?, 0, ?)",
                    (review_author, f"@{USERS[user_index][0]} прокомментировал вашу рецензию", f"/review/{review_index + 1}", _ago(days, 1)),
                )

    # Избранное
    if SEED_FICTIONAL:
        for user_index, item_type, item_id in FAVORITES:
            db.execute(
                "INSERT OR IGNORE INTO favorites (user_id, item_type, item_id, created_at) VALUES (?, ?, ?, ?)",
                (user_index + 1, item_type, item_id, _ago(random.randint(1, 50))),
            )
    for user_index, rap_index in [(0, 1), (1, 0), (2, 3), (3, 2)]:
        db.execute(
            "INSERT OR IGNORE INTO favorites (user_id, item_type, item_id, created_at) VALUES (?, 'album', ?, ?)",
            (user_index + 1, album_offset + rap_index + 1, _ago(random.randint(1, 30))),
        )

    # Обсуждения
    for user_index, title, body, *posts in THREADS:
        cur = db.execute(
            "INSERT INTO threads (user_id, title, body, created_at) VALUES (?, ?, ?, ?)",
            (user_index + 1, title, body, _ago(random.randint(3, 20))),
        )
        thread_id = cur.lastrowid
        for post_user_index, post_body, days in posts:
            db.execute(
                "INSERT INTO posts (thread_id, user_id, body, created_at) VALUES (?, ?, ?, ?)",
                (thread_id, post_user_index + 1, post_body, _ago(days, 2)),
            )
            if post_user_index != user_index:
                db.execute(
                    "INSERT INTO notifications (user_id, text, link, is_read, created_at) VALUES (?, ?, ?, 0, ?)",
                    (user_index + 1, f"@{USERS[post_user_index][0]} ответил в вашей теме «{title}»", f"/discussions/{thread_id}", _ago(days, 2)),
                )

    # Пара системных уведомлений
    for user_id in range(1, 5):
        db.execute(
            "INSERT INTO notifications (user_id, text, link, is_read, created_at) VALUES (?, ?, ?, 1, ?)",
            (user_id, "Добро пожаловать в «Резонанс»! Настройте профиль и начните слушать.", "/settings", _ago(30)),
        )
