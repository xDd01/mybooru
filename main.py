#!/usr/bin/env python3
import os
import hashlib
import re
from fastapi import FastAPI, Depends, UploadFile, Form, HTTPException, Body
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from sqlalchemy.orm import Session
from PIL import Image


from config import Config
from database import Base, engine, get_db
from models import Post, Tag

# --- ensure folders exist ---
os.makedirs(Config.UPLOAD_DIR, exist_ok=True)
os.makedirs(Config.THUMBNAILS_DIR, exist_ok=True)

# --- init app ---
app = FastAPI(title="Booru")

app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

# create DB on first run
if not os.path.exists(Config.DB_PATH):
    Base.metadata.create_all(bind=engine)
    print("✅ База данных создана:", Config.DB_PATH)


# --- helpers ---
def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS


def calculate_hashes(file_bytes: bytes):
    sha256 = hashlib.sha256(file_bytes).hexdigest()
    md5 = hashlib.md5(file_bytes).hexdigest()
    return sha256, md5


def sanitize_tag(tag: str) -> str:
    if not re.match(r"^[a-z0-9_-]+$", tag):
        raise ValueError(f"Invalid tag: {tag}. Allowed: [a-z0-9_-]")
    return tag


def generate_thumbnail(source_path: str, dest_path: str, size=(300, 300)):
    """Создание миниатюры с сохранением пропорций"""
    try:
        with Image.open(source_path) as img:
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")
            img.thumbnail(size, Image.LANCZOS)
            img.save(dest_path, "JPEG", quality=70)
    except Exception as e:
        print(f"❌ Ошибка при создании эскиза: {e}")


# --- frontend pages ---
@app.get("/", response_class=HTMLResponse)
async def index_page(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/upload", response_class=HTMLResponse)
async def upload_page(request: Request):
    return templates.TemplateResponse("upload.html", {"request": request})


@app.get("/post/{post_id}", response_class=HTMLResponse)
async def post_page(request: Request, post_id: int):
    return templates.TemplateResponse("post.html", {"request": request, "post_id": post_id})


# --- API ---
@app.put("/api/posts/{post_id}/tags")
def update_post_tags(
    post_id: int,
    tags: list[str] = Body(...),
    db: Session = Depends(get_db)
):
    post = db.query(Post).get(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    post.tags.clear()
    for raw in tags:
        raw = raw.strip().lower()
        if not raw:
            continue
        try:
            clean = sanitize_tag(raw)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        tag = db.query(Tag).filter_by(name=clean).first()
        if not tag:
            tag = Tag(name=clean)
        post.tags.append(tag)

    db.commit()
    db.refresh(post)

    return {"id": post.id, "tags": [t.name for t in post.tags]}


@app.delete("/api/posts/{post_id}")
def delete_post(post_id: int, db: Session = Depends(get_db)):
    post = db.query(Post).get(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    file_path = os.path.join(Config.UPLOAD_DIR, post.filename)
    if os.path.exists(file_path):
        os.remove(file_path)

    db.delete(post)
    db.commit()
    return {"status": "deleted", "id": post_id}


@app.get("/api/posts")
def get_posts(
    tag: str = None,
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    query = db.query(Post)

    if tag:
        # Разделяем по запятым или пробелам
        tags = [t.strip() for t in tag.replace(",", " ").split() if t.strip()]

        include_tags = [t for t in tags if not t.startswith("-")]
        exclude_tags = [t[1:] for t in tags if t.startswith("-")]

        if include_tags:
            # Посты, у которых есть хотя бы один из нужных тегов
            query = query.join(Post.tags).filter(Tag.name.in_(include_tags)).distinct()

        if exclude_tags:
            # Исключаем посты, у которых есть хотя бы один из запрещённых тегов
            query = query.filter(
                ~Post.tags.any(Tag.name.in_(exclude_tags))
            )

    total = query.count()

    posts = (
        query.order_by(Post.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "results": [
            {
                "id": p.id,
                "filename": p.filename,
                "file_type": p.file_type,
                "tags": [t.name for t in p.tags],
                "thumbnail": f"{p.filename.rsplit('.', 1)[0]}.jpg" if p.file_type == "image" else None
            } for p in posts
        ]
    }


@app.get("/api/posts/{post_id}")
def get_post(post_id: int, db: Session = Depends(get_db)):
    post = db.query(Post).get(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return {
        "id": post.id,
        "filename": post.filename,
        "file_type": post.file_type,
        "tags": [t.name for t in post.tags],
        "thumbnail": f"{post.filename.rsplit('.', 1)[0]}.jpg" if post.file_type == "image" else None
    }


@app.get("/api/tags")
def search_tags(query: str = "", db: Session = Depends(get_db)):
    if not query:
        return []
    tags = db.query(Tag).filter(Tag.name.like(f"{query}%")).limit(10).all()
    return [t.name for t in tags]


@app.post("/api/upload")
async def upload_file(
    file: UploadFile,
    tags: str = Form(""),
    db: Session = Depends(get_db)
):
    if not allowed_file(file.filename):
        raise HTTPException(status_code=400, detail="Invalid file type")

    file_bytes = await file.read()
    sha256, md5 = calculate_hashes(file_bytes)
    ext = file.filename.rsplit(".", 1)[1].lower()

    unique_name = f"{sha256}_{md5}.{ext}"
    file_path = os.path.join(Config.UPLOAD_DIR, unique_name)

    existing_post = db.query(Post).filter_by(filename=unique_name).first()
    if existing_post:
        return {
            "status": "exists",
            "id": existing_post.id,
            "filename": existing_post.filename
        }

    if not os.path.exists(file_path):
        with open(file_path, "wb") as f:
            f.write(file_bytes)

    file_type = "video" if ext in ["mp4", "webm"] else "image"
    post = Post(filename=unique_name, file_type=file_type)

    thumbnail_name = None
    if file_type == "image":
        thumbnail_name = f"{sha256}_{md5}.jpg"
        thumb_path = os.path.join(Config.THUMBNAILS_DIR, thumbnail_name)
        generate_thumbnail(file_path, thumb_path)

    tags_list = []
    for raw in tags.split(","):
        raw = raw.strip().lower()
        if not raw:
            continue
        try:
            clean = sanitize_tag(raw)
            tags_list.append(clean)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

    for name in tags_list:
        tag = db.query(Tag).filter_by(name=name).first()
        if not tag:
            tag = Tag(name=name)
        post.tags.append(tag)

    db.add(post)
    db.commit()
    db.refresh(post)

    return {
        "status": "ok",
        "id": post.id,
        "filename": unique_name,
        "thumbnail": thumbnail_name,
        "sha256": sha256,
        "md5": md5,
        "tags": tags_list
    }


# --- file serving ---
@app.get("/api/files/{filename}")
async def serve_file(filename: str):
    file_path = os.path.join(Config.UPLOAD_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(file_path)


@app.get("/api/thumbnails/{filename}")
async def serve_thumbnail(filename: str):
    file_path = os.path.join(Config.THUMBNAILS_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Thumbnail not found")
    return FileResponse(file_path)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)