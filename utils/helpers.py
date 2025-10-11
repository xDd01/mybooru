import hashlib
import re

from config import Config


def allowed_file(filename: str) -> bool:
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS
    )


def calculate_hashes(file_bytes: bytes):
    sha256 = hashlib.sha256(file_bytes).hexdigest()
    md5 = hashlib.md5(file_bytes).hexdigest()
    return sha256, md5


def sanitize_tag(tag: str) -> str:
    if not re.match(r"^[a-z0-9_-]+$", tag):
        raise ValueError(f"Invalid tag: {tag}. Allowed: [a-z0-9_-]")
    return tag
