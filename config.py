import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    DB_PATH = os.path.join(BASE_DIR, "booru.db")
    SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_PATH}"
    UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
    THUMBNAILS_DIR = os.path.join(BASE_DIR, "thumbnails")
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "mp4", "webm"}
    ADMIN_LOGIN = "admin"
    ADMIN_PASSWORD = "password123"
    ADMIN_TOKEN = "supersecret123"
