"""Управление пользователями «Резонанса».

Примеры:
    python manage.py list-users
    python manage.py create-user
    python manage.py set-password ksenia
    python manage.py delete-user someuser --yes
    python manage.py delete-demo-users --yes
"""

import argparse
import getpass
import sys

from db import get_db
from wsgi import app

DEMO_USERS = ("ksenia", "dmitry", "anya", "mark")


def ask_password() -> str:
    password = getpass.getpass("Новый пароль: ")
    if len(password) < 8:
        raise SystemExit("Пароль должен быть не короче 8 символов.")
    if password != getpass.getpass("Повторите пароль: "):
        raise SystemExit("Пароли не совпадают.")
    return password


def main():
    parser = argparse.ArgumentParser(description="Управление пользователями «Резонанса»")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list-users", help="Показать пользователей")

    create = sub.add_parser("create-user", help="Создать пользователя")
    create.add_argument("--username")
    create.add_argument("--email")

    set_password = sub.add_parser("set-password", help="Сменить пароль")
    set_password.add_argument("username")

    delete = sub.add_parser("delete-user", help="Удалить пользователя")
    delete.add_argument("username")
    delete.add_argument("--yes", action="store_true")

    demo = sub.add_parser("delete-demo-users", help="Удалить демо-аккаунты")
    demo.add_argument("--yes", action="store_true")

    args = parser.parse_args()

    with app.app_context():
        db = get_db()
        if args.command == "list-users":
            for row in db.execute("SELECT id, username, email, created_at FROM users ORDER BY id"):
                print(f"{row['id']:>4}  {row['username']:<24} {row['email']:<32} {row['created_at']}")
        elif args.command == "create-user":
            from werkzeug.security import generate_password_hash

            username = args.username or input("Имя пользователя: ").strip()
            email = args.email or input("Почта: ").strip().lower()
            if db.execute("SELECT 1 FROM users WHERE username = ? OR email = ?", (username, email)).fetchone():
                raise SystemExit("Такое имя или почта уже заняты.")
            password = ask_password()
            db.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                (username, email, generate_password_hash(password)),
            )
            db.commit()
            print("Пользователь создан:", username)
        elif args.command == "set-password":
            from werkzeug.security import generate_password_hash

            row = db.execute("SELECT id FROM users WHERE username = ?", (args.username,)).fetchone()
            if not row:
                raise SystemExit("Пользователь не найден.")
            db.execute("UPDATE users SET password_hash = ? WHERE id = ?",
                       (generate_password_hash(ask_password()), row["id"]))
            db.commit()
            print("Пароль обновлён:", args.username)
        elif args.command == "delete-user":
            if not args.yes:
                raise SystemExit("Добавьте --yes, чтобы подтвердить удаление.")
            row = db.execute("SELECT id FROM users WHERE username = ?", (args.username,)).fetchone()
            if not row:
                raise SystemExit("Пользователь не найден.")
            db.execute("DELETE FROM users WHERE id = ?", (row["id"],))
            db.commit()
            print("Удалён:", args.username)
        elif args.command == "delete-demo-users":
            if not args.yes:
                raise SystemExit("Добавьте --yes, чтобы подтвердить удаление.")
            placeholders = ",".join("?" for _ in DEMO_USERS)
            db.execute(f"DELETE FROM users WHERE username IN ({placeholders})", DEMO_USERS)
            db.commit()
            print("Демо-аккаунты удалены.")


if __name__ == "__main__":
    sys.exit(main())
