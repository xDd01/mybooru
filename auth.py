from fastapi import APIRouter, HTTPException, Response, Body, Request
from fastapi.responses import JSONResponse
from config import Config

auth_router = APIRouter(tags=["auth"])

def verify_admin(request: Request):
    token = request.cookies.get("admin_token")
    if token != Config.ADMIN_TOKEN:
        raise HTTPException(status_code=403, detail="Not authorized")
    return True


@auth_router.post("/login")
async def login(response: Response, data: dict = Body(...)):
    username = data.get("username")
    password = data.get("password")
    if username == Config.ADMIN_LOGIN and password == Config.ADMIN_PASSWORD:
        resp = JSONResponse({"status": "ok"})
        resp.set_cookie(
            key="admin_token",
            value=Config.ADMIN_TOKEN,
            httponly=True,
            secure=False,  # при HTTPS — True
            samesite="lax",
            max_age=3600 * 24 * 7,
        )
        return resp
    raise HTTPException(status_code=401, detail="Invalid credentials")


@auth_router.post("/logout")
async def logout(response: Response):
    resp = JSONResponse({"status": "logged_out"})
    resp.delete_cookie("admin_token")
    return resp