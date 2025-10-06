#!/usr/bin/env python3
import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from config import Config
from database import Base, engine
from routes import frontend, posts, files, tags
from auth import auth_router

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

# --- Routers ---
app.include_router(auth_router, prefix="/api")
app.include_router(posts.router, prefix="/api")
app.include_router(tags.router, prefix="/api")
app.include_router(files.router, prefix="/api")
app.include_router(frontend.router)

# --- MAIN ---
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)