from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, and_
from sqlalchemy.orm import selectinload

from models import get_db, User, Capsule, CapsuleStatus
from schemas.capsule import CapsuleCreate, CapsuleUpdate, CapsuleResponse, CapsuleDetailResponse
from .dependencies import get_current_user

router = APIRouter(prefix="/capsules", tags=["胶囊"])


@router.post("", response_model=CapsuleResponse)
async def create_capsule(
    capsule_data: CapsuleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    new_capsule = Capsule(
        **capsule_data.model_dump(exclude_unset=True),
        owner_id=current_user.id
    )
    
    db.add(new_capsule)
    await db.commit()
    await db.refresh(new_capsule)
    
    return new_capsule


@router.get("", response_model=List[CapsuleResponse])
async def list_my_capsules(
    status: Optional[CapsuleStatus] = Query(None, description="胶囊状态筛选"),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = select(Capsule).where(
        or_(
            Capsule.owner_id == current_user.id,
            Capsule.recipient_id == current_user.id
        )
    )
    
    if status:
        query = query.where(Capsule.status == status)
    
    query = query.order_by(Capsule.created_at.desc()).offset(skip).limit(limit)
    
    result = await db.execute(query)
    capsules = result.scalars().all()
    
    return list(capsules)


@router.get("/{capsule_id}", response_model=CapsuleDetailResponse)
async def get_capsule_detail(
    capsule_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = select(Capsule).options(
        selectinload(Capsule.media),
        selectinload(Capsule.trigger_conditions)
    ).where(Capsule.id == capsule_id)
    
    result = await db.execute(query)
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
                detail="无权查看此胶囊"
            )
    
    if capsule.status == CapsuleStatus.SEALED:
        if capsule.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="此胶囊尚未解锁"
            )
    
    return CapsuleDetailResponse(
        **CapsuleResponse.model_validate(capsule).model_dump(),
        media=capsule.media,
        trigger_conditions=capsule.trigger_conditions
    )


@router.put("/{capsule_id}", response_model=CapsuleResponse)
async def update_capsule(
    capsule_id: int,
    capsule_update: CapsuleUpdate,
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
            detail="只能修改自己的胶囊"
        )
    
    if capsule.status != CapsuleStatus.SEALED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="胶囊已解锁，无法修改"
        )
    
    update_data = capsule_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(capsule, key, value)
    
    await db.commit()
    await db.refresh(capsule)
    
    return capsule


@router.delete("/{capsule_id}")
async def delete_capsule(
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
    
    if capsule.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只能删除自己的胶囊"
        )
    
    await db.delete(capsule)
    await db.commit()
    
    return {"message": "胶囊已删除"}
