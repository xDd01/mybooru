# schemas.py
from typing import List, Optional

from pydantic import BaseModel, Field


# --- TAGS ---
class TagSchema(BaseModel):
    name: str = Field(..., example="nature")

    class Config:
        from_attributes = True


# --- POSTS ---
class PostBase(BaseModel):
    id: int = Field(..., example=42)
    filename: str = Field(..., example="abcd1234efgh5678.jpg")
    file_type: str = Field(..., example="image")
    tags: List[str] = Field(..., example=["nature", "sunset"])
    thumbnail: Optional[str] = Field(None, example="abcd1234efgh5678.jpg")

    class Config:
        from_attributes = True


class PostListResponse(BaseModel):
    total: int = Field(..., example=125)
    page: int = Field(..., example=1)
    limit: int = Field(..., example=20)
    results: List[PostBase]


class PostTagUpdateResponse(BaseModel):
    id: int = Field(..., example=42)
    tags: List[str] = Field(..., example=["night", "city"])


class DeleteResponse(BaseModel):
    status: str = Field(..., example="deleted")
    id: int = Field(..., example=42)


class UploadResponse(BaseModel):
    status: str = Field(..., example="ok")
    id: int = Field(..., example=99)
    filename: str = Field(..., example="hashhash12345.jpg")
    tags: List[str] = Field(..., example=["travel", "mountain"])


# --- AUTH ---
class LoginRequest(BaseModel):
    username: str = Field(..., example="admin")
    password: str = Field(..., example="secret123")


class LoginResponse(BaseModel):
    status: str = Field(..., example="ok")


class LogoutResponse(BaseModel):
    status: str = Field(..., example="logged_out")


class AuthStatus(BaseModel):
    authorized: bool = Field(..., example=True)
