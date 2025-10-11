import os

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from config import Config
from routes.auth import verify_admin

router = APIRouter(tags=["files"])


@router.get("/api/files/{filename}")
async def serve_file(filename: str, _admin: bool = Depends(verify_admin)):
    path = os.path.join(Config.UPLOAD_DIR, filename)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path)


@router.get("/api/thumbnails/{filename}")
async def serve_thumbnail(filename: str, _admin: bool = Depends(verify_admin)):
    path = os.path.join(Config.THUMBNAILS_DIR, filename)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Thumbnail not found")
    return FileResponse(path)
