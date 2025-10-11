from PIL import Image


def generate_thumbnail(source_path: str, dest_path: str, size=(300, 300)):
    try:
        with Image.open(source_path) as img:
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")
            img.thumbnail(size, Image.LANCZOS)
            img.save(dest_path, "JPEG", quality=70)
    except Exception as e:
        print(f"❌ Ошибка при создании миниатюры: {e}")
