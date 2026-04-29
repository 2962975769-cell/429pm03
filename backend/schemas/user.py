from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class UserBase(BaseModel):
    nickname: Optional[str] = Field(None, max_length=64)
    avatar_url: Optional[str] = Field(None, max_length=512)


class UserCreate(UserBase):
    openid: str = Field(..., max_length=128)
    session_key: Optional[str] = Field(None, max_length=128)
    unionid: Optional[str] = Field(None, max_length=128)


class UserUpdate(UserBase):
    pass


class UserResponse(UserBase):
    id: int
    openid: Optional[str] = None
    unionid: Optional[str] = None
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
