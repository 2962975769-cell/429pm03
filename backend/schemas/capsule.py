from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class CapsuleBase(BaseModel):
    title: str = Field(..., max_length=128)
    description: Optional[str] = None
    recipient_name: Optional[str] = Field(None, max_length=64)
    is_public: bool = False
    allow_reply: bool = True


class CapsuleCreate(CapsuleBase):
    recipient_id: Optional[int] = None


class CapsuleUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=128)
    description: Optional[str] = None
    is_public: Optional[bool] = None
    allow_reply: Optional[bool] = None


class CapsuleResponse(CapsuleBase):
    id: int
    owner_id: int
    recipient_id: Optional[int]
    status: str
    unlock_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class CapsuleDetailResponse(CapsuleResponse):
    media: List = []
    trigger_conditions: List = []
