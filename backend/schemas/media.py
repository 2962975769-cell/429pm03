from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from models.models import MediaType


class MediaBase(BaseModel):
    media_type: MediaType
    content: Optional[str] = None
    file_name: Optional[str] = Field(None, max_length=256)
    sort_order: int = 0


class MediaCreate(MediaBase):
    capsule_id: int
    file_path: Optional[str] = Field(None, max_length=512)
    file_size: Optional[int] = None
    mime_type: Optional[str] = Field(None, max_length=128)
    duration: Optional[int] = None
    thumbnail_path: Optional[str] = Field(None, max_length=512)


class MediaResponse(MediaBase):
    id: int
    capsule_id: int
    file_path: Optional[str]
    file_size: Optional[int]
    mime_type: Optional[str]
    duration: Optional[int]
    thumbnail_path: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True
