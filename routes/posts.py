import os

from fastapi import APIRouter, Body, Depends, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from config import Config
from database import get_db
from repositories.post_repository import PostRepository
from routes.auth import verify_admin
from schemas import (
    DeleteResponse,
    PostBase,
    PostListResponse,
    PostTagUpdateResponse,
    UploadResponse,
)
from utils.helpers import allowed_file, calculate_hashes
from utils.thumbnails import generate_thumbnail

router = APIRouter(tags=["posts"])


@router.get(
    "/api/posts",
    response_model=PostListResponse,
    summary="Получение постов",
)
def get_posts(
    tag: str = None,
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db),
    _admin: bool = Depends(verify_admin),
):
    repo = PostRepository(db)
    total, posts = repo.get_posts(tag, page, limit)

    results = [
        PostBase(
            id=p.id,
            filename=p.filename,
            file_type=p.file_type,
            tags=[t.name for t in p.tags],
            thumbnail=(
                f"{p.filename.rsplit('.', 1)[0]}.jpg"
                if p.file_type == "image"
                else None
            ),
        )
        for p in posts
    ]

    return PostListResponse(total=total, page=page, limit=limit, results=results)


@router.get(
    "/api/posts/{post_id}",
    response_model=PostBase,
    summary="Получение поста",
)
def get_post(
    post_id: int,
    db: Session = Depends(get_db),
    _admin: bool = Depends(verify_admin),
):
    repo = PostRepository(db)
    post = repo.get_post(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    return PostBase(
        id=post.id,
        filename=post.filename,
        file_type=post.file_type,
        tags=[t.name for t in post.tags],
        thumbnail=(
            f"{post.filename.rsplit('.', 1)[0]}.jpg"
            if post.file_type == "image"
            else None
        ),
    )


@router.put(
    "/api/posts/{post_id}/tags",
    response_model=PostTagUpdateResponse,
    summary="Обновление тегов поста",
)
def update_post_tags(
    post_id: int,
    tags: list[str] = Body(...),
    db: Session = Depends(get_db),
    _admin: bool = Depends(verify_admin),
):
    repo = PostRepository(db)
    post = repo.update_tags(post_id, tags)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    return PostTagUpdateResponse(id=post.id, tags=[t.name for t in post.tags])


@router.delete(
    "/api/posts/{post_id}",
    response_model=DeleteResponse,
    summary="Удаление поста",
)
def delete_post(
    post_id: int,
    db: Session = Depends(get_db),
    _admin: bool = Depends(verify_admin),
):
    repo = PostRepository(db)
    post = repo.get_post(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    file_path = os.path.join(Config.UPLOAD_DIR, post.filename)
    if os.path.exists(file_path):
        os.remove(file_path)

    repo.delete_post(post_id)
    return DeleteResponse(status="deleted", id=post_id)


@router.post(
    "/api/upload",
    response_model=UploadResponse,
    summary="Загрузка поста",
)
async def upload_file(
    file: UploadFile,
    tags: str = Form(""),
    db: Session = Depends(get_db),
    _admin: bool = Depends(verify_admin),
):
    repo = PostRepository(db)

    if not allowed_file(file.filename):
        raise HTTPException(status_code=400, detail="Invalid file type")

    file_bytes = await file.read()
    sha256, md5 = calculate_hashes(file_bytes)
    ext = file.filename.rsplit(".", 1)[1].lower()
    unique_name = f"{sha256}_{md5}.{ext}"
    file_path = os.path.join(Config.UPLOAD_DIR, unique_name)

    if repo.get_post_by_filename(unique_name):
        return UploadResponse(status="exists", id=0, filename=unique_name, tags=[])

    with open(file_path, "wb") as f:
        f.write(file_bytes)

    file_type = "video" if ext in ["mp4", "webm"] else "image"
    if file_type == "image":
        thumb_path = os.path.join(Config.THUMBNAILS_DIR, f"{sha256}_{md5}.jpg")
        generate_thumbnail(file_path, thumb_path)

    clean_tags = [t.strip() for t in tags.split(",") if t.strip()]
    post = repo.create_post(unique_name, file_type, clean_tags)

    return UploadResponse(
        status="ok",
        id=post.id,
        filename=unique_name,
        tags=[t.name for t in post.tags],
    )
