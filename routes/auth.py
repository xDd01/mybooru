# routes/auth.py
from fastapi import APIRouter, HTTPException, Response, Depends, Request
from fastapi.responses import JSONResponse
from config import Config
from schemas import LoginRequest, LoginResponse, LogoutResponse, AuthStatus

router = APIRouter(tags=["auth"])


def verify_admin(request: Request):
    token = request.cookies.get("admin_token")
    if token != Config.ADMIN_TOKEN:
        raise HTTPException(status_code=403, detail="Not authorized")
    return True


@router.post(
    "/api/login", 
    response_model=LoginResponse,
    summary="Логин",
    description="Добавляет в куки токен админа. "
    )
async def login(response: Response, data: LoginRequest):
    if data.username == Config.ADMIN_LOGIN and data.password == Config.ADMIN_PASSWORD:
        resp = JSONResponse(content={"status": "ok"})
        resp.set_cookie(
            key="admin_token",
            value=Config.ADMIN_TOKEN,
            httponly=True,
            secure=False,  # True при HTTPS
            samesite="lax",
            max_age=3600 * 24 * 7,
        )
        return resp
    raise HTTPException(status_code=401, detail="Invalid credentials")


@router.post(
    "/api/logout", 
    response_model=LogoutResponse,
    summary="Выход",
    description="Удаление из куки токен админа. "
    )
async def logout(response: Response):
    resp = JSONResponse(content={"status": "logged_out"})
    resp.delete_cookie("admin_token")
    return resp


@router.get(
    "/api/auth/status", 
    response_model=AuthStatus,
    summary="Получение статуса входа.",
    )
async def auth_status(request: Request):
    token = request.cookies.get("admin_token")
    return AuthStatus(authorized=(token == Config.ADMIN_TOKEN))
