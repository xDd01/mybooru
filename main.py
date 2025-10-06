#!/usr/bin/env python3
import os
import re
import hashlib
from fastapi import (
    FastAPI, Depends, UploadFile, Form, HTTPException, Body, Request, Response
)
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from PIL import Image

from config import Config
from database import Base, engine, get_db
from models import Post, Tag

# --- Ensure folders exist ---
os.makedirs(Config.UPLOAD_DIR, exist_ok=True)
os.makedirs(Config.THUMBNAILS_DIR, exist_ok=True)

# --- Init app ---
app = FastAPI(title="Booru")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# --- Create DB on first run ---
if not os.path.exists(Config.DB_PATH):
    Base.metadata.create_all(bind=engine)
    print("✅ База данных создана:", Config.DB_PATH)


# --- Helpers ---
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


# --- AUTH HELPERS ---
def verify_admin(request: Request):
    token = request.cookies.get("admin_token")
    if token != Config.ADMIN_TOKEN:
        raise HTTPException(status_code=403, detail="Not authorized")
    return True


@app.post("/api/login")
async def login(response: Response, data: dict = Body(...)):
    username = data.get("username")
    password = data.get("password")
    if username == Config.ADMIN_LOGIN and password == Config.ADMIN_PASSWORD:
        resp = JSONResponse({"status": "ok"})
        resp.set_cookie(
            key="admin_token",
            value=Config.ADMIN_TOKEN,
            httponly=True,
            secure=False,  # установить True при HTTPS
            samesite="lax",
            max_age=3600 * 24 * 7,
        )
        return resp
    raise HTTPException(status_code=401, detail="Invalid credentials")


@app.post("/api/logout")
async def logout(response: Response):
    resp = JSONResponse({"status": "logged_out"})
    resp.delete_cookie("admin_token")
    return resp


# --- FRONTEND PAGES ---
@app.get("/", response_class=HTMLResponse)
async def index_page(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/upload", response_class=HTMLResponse)
async def upload_page(request: Request):
    return templates.TemplateResponse("upload.html", {"request": request})


@app.get("/post/{post_id}", response_class=HTMLResponse)
async def post_page(request: Request, post_id: int):
    return templates.TemplateResponse("post.html", {"request": request, "post_id": post_id})


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


# --- API ROUTES ---
@app.get("/api/posts")
def get_posts(
    tag: str = None,
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db),
    _admin: bool = Depends(verify_admin)
):
    query = db.query(Post)

    if tag:
        # Разделяем по запятым или пробелам
        tags = [t.strip() for t in tag.replace(",", " ").split() if t.strip()]
        include_tags = [t for t in tags if not t.startswith("-")]
        exclude_tags = [t[1:] for t in tags if t.startswith("-")]

        if include_tags:
            query = query.join(Post.tags).filter(Tag.name.in_(include_tags)).distinct()
        if exclude_tags:
            query = query.filter(~Post.tags.any(Tag.name.in_(exclude_tags)))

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
                "thumbnail": f"{p.filename.rsplit('.', 1)[0]}.jpg"
                if p.file_type == "image"
                else None,
            }
            for p in posts
        ],
    }


@app.get("/api/posts/{post_id}")
def get_post(post_id: int, db: Session = Depends(get_db), _admin: bool = Depends(verify_admin)):
    post = db.query(Post).get(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return {
        "id": post.id,
        "filename": post.filename,
        "file_type": post.file_type,
        "tags": [t.name for t in post.tags],
        "thumbnail": f"{post.filename.rsplit('.', 1)[0]}.jpg"
        if post.file_type == "image"
        else None,
    }


@app.put("/api/posts/{post_id}/tags")
def update_post_tags(
    post_id: int,
    tags: list[str] = Body(...),
    db: Session = Depends(get_db),
    _admin: bool = Depends(verify_admin)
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
def delete_post(post_id: int, db: Session = Depends(get_db), _admin: bool = Depends(verify_admin)):
    post = db.query(Post).get(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    file_path = os.path.join(Config.UPLOAD_DIR, post.filename)
    if os.path.exists(file_path):
        os.remove(file_path)

    db.delete(post)
    db.commit()
    return {"status": "deleted", "id": post_id}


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
    db: Session = Depends(get_db),
    _admin: bool = Depends(verify_admin)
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
        return {"status": "exists", "id": existing_post.id, "filename": existing_post.filename}

    with open(file_path, "wb") as f:
        f.write(file_bytes)

    file_type = "video" if ext in ["mp4", "webm"] else "image"
    post = Post(filename=unique_name, file_type=file_type)

    if file_type == "image":
        thumb_name = f"{sha256}_{md5}.jpg"
        thumb_path = os.path.join(Config.THUMBNAILS_DIR, thumb_name)
        generate_thumbnail(file_path, thumb_path)

    for raw in tags.split(","):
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

    db.add(post)
    db.commit()
    db.refresh(post)

    return {
        "status": "ok",
        "id": post.id,
        "filename": unique_name,
        "file_type": file_type,
        "tags": [t.name for t in post.tags],
    }


# --- File serving ---
@app.get("/api/files/{filename}")
async def serve_file(filename: str, _admin: bool = Depends(verify_admin)):
    file_path = os.path.join(Config.UPLOAD_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(file_path)


@app.get("/api/thumbnails/{filename}")
async def serve_thumbnail(filename: str, _admin: bool = Depends(verify_admin)):
    file_path = os.path.join(Config.THUMBNAILS_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Thumbnail not found")
    return FileResponse(file_path)


# --- MAIN ---
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
