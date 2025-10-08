import os
from fastapi import APIRouter, Depends, UploadFile, Form, HTTPException, Body
from sqlalchemy.orm import Session
from config import Config
from database import get_db
from models import Post, Tag
from routes.auth import verify_admin
from utils.helpers import allowed_file, calculate_hashes, sanitize_tag
from utils.thumbnails import generate_thumbnail
from schemas import (
    PostListResponse,
    PostBase,
    PostTagUpdateResponse,
    DeleteResponse,
    UploadResponse,
)

router = APIRouter(tags=["posts"])


@router.get(
    "/api/posts", 
    response_model=PostListResponse,
    summary="Получение постов",
    description="Получает постов "
    )
def get_posts(
    tag: str = None,
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db),
    _admin: bool = Depends(verify_admin),
):
    query = db.query(Post)

    if tag:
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

    results = [
        PostBase(
            id=p.id,
            filename=p.filename,
            file_type=p.file_type,
            tags=[t.name for t in p.tags],
            thumbnail=f"{p.filename.rsplit('.', 1)[0]}.jpg"
            if p.file_type == "image"
            else None,
        )
        for p in posts
    ]

    return PostListResponse(total=total, page=page, limit=limit, results=results)


@router.get(
    "/api/posts/{post_id}", 
    response_model=PostBase,
    summary="Получение поста",
    description="Получение поста"
    )
def get_post(
    post_id: int,
    db: Session = Depends(get_db),
    _admin: bool = Depends(verify_admin),
):
    post = db.query(Post).get(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    return PostBase(
        id=post.id,
        filename=post.filename,
        file_type=post.file_type,
        tags=[t.name for t in post.tags],
        thumbnail=f"{post.filename.rsplit('.', 1)[0]}.jpg"
        if post.file_type == "image"
        else None,
    )


@router.put(
    "/api/posts/{post_id}/tags", 
    response_model=PostTagUpdateResponse,
    summary="Обновление тэгов поста",
    description="Обновление тэгов поста"
    )
def update_post_tags(
    post_id: int,
    tags: list[str] = Body(...),
    db: Session = Depends(get_db),
    _admin: bool = Depends(verify_admin),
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
        tag = db.query(Tag).filter_by(name=clean).first() or Tag(name=clean)
        post.tags.append(tag)

    db.commit()
    db.refresh(post)
    return PostTagUpdateResponse(id=post.id, tags=[t.name for t in post.tags])


@router.delete(
    "/api/posts/{post_id}", 
    response_model=DeleteResponse,
    summary="Удаление поста",
    description="Удаление поста"
    )
def delete_post(
    post_id: int,
    db: Session = Depends(get_db),
    _admin: bool = Depends(verify_admin),
):
    post = db.query(Post).get(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    file_path = os.path.join(Config.UPLOAD_DIR, post.filename)
    if os.path.exists(file_path):
        os.remove(file_path)

    db.delete(post)
    db.commit()
    return DeleteResponse(status="deleted", id=post_id)


@router.post(
    "/api/upload", 
    response_model=UploadResponse,
    summary="Загрузка поста",
    description="Загрузка поста"
    )
async def upload_file(
    file: UploadFile,
    tags: str = Form(""),
    db: Session = Depends(get_db),
    _admin: bool = Depends(verify_admin),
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
        return UploadResponse(status="exists", id=existing_post.id, filename=unique_name, tags=[])

    with open(file_path, "wb") as f:
        f.write(file_bytes)

    file_type = "video" if ext in ["mp4", "webm"] else "image"
    post = Post(filename=unique_name, file_type=file_type)

    if file_type == "image":
        thumb_path = os.path.join(Config.THUMBNAILS_DIR, f"{sha256}_{md5}.jpg")
        generate_thumbnail(file_path, thumb_path)

    clean_tags = []
    for raw in tags.split(","):
        raw = raw.strip().lower()
        if not raw:
            continue
        clean = sanitize_tag(raw)
        tag = db.query(Tag).filter_by(name=clean).first() or Tag(name=clean)
        post.tags.append(tag)
        clean_tags.append(clean)

    db.add(post)
    db.commit()
    db.refresh(post)

    return UploadResponse(
        status="ok",
        id=post.id,
        filename=unique_name,
        tags=clean_tags,
    )
