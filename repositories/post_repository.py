from typing import List, Optional

from sqlalchemy.orm import Session

from models import Post, Tag
from utils.helpers import sanitize_tag


class PostRepository:
    """Работа с таблицей Post и связанными тегами."""

    def __init__(self, db: Session):
        self.db = db

    # --- Получение списка постов ---
    def get_posts(self, tag: Optional[str], page: int, limit: int):
        query = self.db.query(Post)

        if tag:
            tags = [t.strip() for t in tag.replace(",", " ").split() if t.strip()]
            include_tags = [t for t in tags if not t.startswith("-")]
            exclude_tags = [t[1:] for t in tags if t.startswith("-")]
            if include_tags:
                query = (
                    query.join(Post.tags).filter(Tag.name.in_(include_tags)).distinct()
                )
            if exclude_tags:
                query = query.filter(~Post.tags.any(Tag.name.in_(exclude_tags)))

        total = query.count()
        posts = (
            query.order_by(Post.created_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return total, posts

    # --- Получение одного поста ---
    def get_post(self, post_id: int) -> Optional[Post]:
        return self.db.query(Post).get(post_id)

    # --- Обновление тегов ---
    def update_tags(self, post_id: int, tags: List[str]) -> Post:
        post = self.db.query(Post).get(post_id)
        if not post:
            return None

        post.tags.clear()
        for raw in tags:
            clean = sanitize_tag(raw.strip().lower())
            tag = self.db.query(Tag).filter_by(name=clean).first() or Tag(name=clean)
            post.tags.append(tag)

        self.db.commit()
        self.db.refresh(post)
        return post

    # --- Удаление поста ---
    def delete_post(self, post_id: int) -> Optional[Post]:
        post = self.db.query(Post).get(post_id)
        if not post:
            return None

        self.db.delete(post)
        self.db.commit()
        return post

    # --- Проверка существования файла ---
    def get_post_by_filename(self, filename: str) -> Optional[Post]:
        return self.db.query(Post).filter_by(filename=filename).first()

    # --- Создание нового поста ---
    def create_post(self, filename: str, file_type: str, tags: List[str]) -> Post:
        post = Post(filename=filename, file_type=file_type)

        for raw in tags:
            clean = sanitize_tag(raw.strip().lower())
            tag = self.db.query(Tag).filter_by(name=clean).first() or Tag(name=clean)
            post.tags.append(tag)

        self.db.add(post)
        self.db.commit()
        self.db.refresh(post)
        return post
