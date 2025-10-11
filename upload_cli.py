#!/usr/bin/env python3
import argparse
import json
import os
import sys

import requests

# === Настройки ===
BASE_URL = "http://127.0.0.1:8000"  # Измени при деплое
COOKIE_FILE = os.path.expanduser("./booru_cookie.json")


def save_cookies(session):
    """Сохраняет куки администратора"""
    with open(COOKIE_FILE, "w") as f:
        json.dump(session.cookies.get_dict(), f)


def load_cookies(session):
    """Загружает куки администратора"""
    if os.path.exists(COOKIE_FILE):
        with open(COOKIE_FILE, "r") as f:
            cookies = json.load(f)
            session.cookies.update(cookies)


def login(session, username: str, password: str):
    """Авторизация и сохранение cookie"""
    url = f"{BASE_URL}/api/login"
    res = session.post(url, json={"username": username, "password": password})
    if res.status_code != 200:
        print("❌ Ошибка входа:", res.text)
        sys.exit(1)
    print("✅ Вход выполнен успешно")
    save_cookies(session)


def upload_file(session, file_path: str, tags: str):
    """Загружает файл с тегами"""
    url = f"{BASE_URL}/api/upload"

    if not os.path.exists(file_path):
        print(f"❌ Файл не найден: {file_path}")
        return

    with open(file_path, "rb") as f:
        files = {"file": (os.path.basename(file_path), f)}
        data = {"tags": tags}

        res = session.post(url, files=files, data=data)
        if res.status_code == 200:
            print(f"✅ {file_path} загружен")
            print("Ответ:", res.json())
        else:
            print(f"❌ Ошибка при загрузке {file_path}: {res.status_code}")
            print(res.text)


def main():
    parser = argparse.ArgumentParser(
        description="CLI для загрузки файлов в Booru backend с авторизацией через куки."
    )
    parser.add_argument(
        "files", nargs="+", help="пути к файлам, которые нужно загрузить"
    )
    parser.add_argument(
        "-t", "--tags", default="", help="теги через запятую, например: cat,dog"
    )
    parser.add_argument("--login", help="войти как администратор (логин)")
    parser.add_argument("--password", help="пароль администратора")

    args = parser.parse_args()

    session = requests.Session()
    load_cookies(session)

    # Если переданы логин/пароль — выполняем вход
    if args.login and args.password:
        login(session, args.login, args.password)

    # Проверяем, авторизован ли пользователь
    test = session.get(f"{BASE_URL}/api/posts?limit=1")
    if test.status_code == 401:
        print("❌ Необходима авторизация. Используйте --login и --password.")
        sys.exit(1)

    # Загружаем файлы
    for path in args.files:
        upload_file(session, path, args.tags)


if __name__ == "__main__":
    main()
