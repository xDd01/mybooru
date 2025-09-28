import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    DB_PATH = os.path.join(BASE_DIR, "booru.db")
    SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_PATH}"
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "mp4", "webm"}