import os
import uuid
from typing import List, Optional
from fastapi import (
    APIRouter, Depends, HTTPException, status,
    UploadFile, File, Form
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models import get_db, User, Capsule, Media, CapsuleStatus, MediaType
from schemas.media import MediaCreate, MediaResponse
from config import settings
from .dependencies import get_current_user

router = APIRouter(prefix="/media", tags=["媒体文件"])


async def save_upload_file(upload_file: UploadFile, sub_dir: str = "media") -> dict:
    upload_dir = os.path.join(settings.UPLOAD_DIR, sub_dir)
    os.makedirs(upload_dir, exist_ok=True)
    
    file_ext = os.path.splitext(upload_file.filename or "")[1] or ".bin"
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(upload_dir, unique_filename)
    
    content = await upload_file.read()
    
    if len(content) > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"文件大小超过限制，最大允许 {settings.MAX_FILE_SIZE / 1024 / 1024} MB"
        )
    
    with open(file_path, "wb") as f:
        f.write(content)
    
    return {
        "file_path": file_path,
        "file_name": upload_file.filename,
        "file_size": len(content),
        "mime_type": upload_file.content_type
    }


def get_media_type_from_mime(mime_type: Optional[str]) -> MediaType:
    if not mime_type:
        return MediaType.TEXT
    
    mime_lower = mime_type.lower()
    
    if mime_lower.startswith("image/"):
        return MediaType.IMAGE
    elif mime_lower.startswith("audio/"):
        return MediaType.AUDIO
    elif mime_lower.startswith("video/"):
        return MediaType.VIDEO
    
    return MediaType.TEXT


@router.post("/upload", response_model=MediaResponse)
async def upload_media(
    capsule_id: int = Form(...),
    file: UploadFile = File(...),
    sort_order: int = Form(0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Capsule).where(Capsule.id == capsule_id))
    capsule = result.scalar_one_or_none()
    
    if not capsule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="胶囊不存在"
        )
    
    if capsule.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只能为自己的胶囊上传媒体"
        )
    
    if capsule.status != CapsuleStatus.SEALED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="胶囊已解锁，无法添加媒体"
        )
    
    file_info = await save_upload_file(file)
    
    media_type = get_media_type_from_mime(file_info["mime_type"])
    
    new_media = Media(
        capsule_id=capsule_id,
        media_type=media_type,
        file_path=file_info["file_path"],
        file_name=file_info["file_name"],
        file_size=file_info["file_size"],
        mime_type=file_info["mime_type"],
        sort_order=sort_order
    )
    
    db.add(new_media)
    await db.commit()
    await db.refresh(new_media)
    
    return new_media


@router.post("/text", response_model=MediaResponse)
async def add_text_media(
    capsule_id: int = Form(...),
    content: str = Form(...),
    sort_order: int = Form(0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Capsule).where(Capsule.id == capsule_id))
    capsule = result.scalar_one_or_none()
    
    if not capsule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="胶囊不存在"
        )
    
    if capsule.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只能为自己的胶囊添加内容"
        )
    
    if capsule.status != CapsuleStatus.SEALED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="胶囊已解锁，无法添加内容"
        )
    
    new_media = Media(
        capsule_id=capsule_id,
        media_type=MediaType.TEXT,
        content=content,
        sort_order=sort_order
    )
    
    db.add(new_media)
    await db.commit()
    await db.refresh(new_media)
    
    return new_media


@router.get("/capsule/{capsule_id}", response_model=List[MediaResponse])
async def get_capsule_media(
    capsule_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Capsule).where(Capsule.id == capsule_id))
    capsule = result.scalar_one_or_none()
    
    if not capsule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="胶囊不存在"
        )
    
    if capsule.owner_id != current_user.id and capsule.recipient_id != current_user.id:
        if not capsule.is_public:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权查看此胶囊的媒体"
            )
    
    if capsule.status == CapsuleStatus.SEALED:
        if capsule.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="此胶囊尚未解锁"
            )
    
    query = select(Media).where(Media.capsule_id == capsule_id).order_by(Media.sort_order)
    result = await db.execute(query)
    media_list = result.scalars().all()
    
    return list(media_list)


@router.delete("/{media_id}")
async def delete_media(
    media_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(
        select(Media).join(Capsule).where(Media.id == media_id)
    )
    media = result.scalar_one_or_none()
    
    if not media:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="媒体文件不存在"
        )
    
    capsule_result = await db.execute(select(Capsule).where(Capsule.id == media.capsule_id))
    capsule = capsule_result.scalar_one_or_none()
    
    if capsule and capsule.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只能删除自己胶囊的媒体"
        )
    
    if capsule and capsule.status != CapsuleStatus.SEALED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="胶囊已解锁，无法删除媒体"
        )
    
    if media.file_path and os.path.exists(media.file_path):
        try:
            os.remove(media.file_path)
        except Exception:
            pass
    
    await db.delete(media)
    await db.commit()
    
    return {"message": "媒体文件已删除"}
