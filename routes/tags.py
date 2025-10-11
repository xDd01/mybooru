from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from models import Tag

router = APIRouter(tags=["tags"])


@router.get("/api/tags")
def search_tags(query: str = "", db: Session = Depends(get_db)):
    if not query:
        return []
    tags = db.query(Tag).filter(Tag.name.like(f"{query}%")).limit(10).all()
    return [t.name for t in tags]
