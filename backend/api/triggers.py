from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from models import get_db, User, Capsule, TriggerCondition, CapsuleStatus
from schemas.trigger import TriggerConditionCreate, TriggerConditionResponse
from services.trigger import TriggerService
from .dependencies import get_current_user

router = APIRouter(prefix="/triggers", tags=["触发条件"])


@router.post("", response_model=TriggerConditionResponse)
async def create_trigger_condition(
    trigger_data: TriggerConditionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Capsule).where(Capsule.id == trigger_data.capsule_id))
    capsule = result.scalar_one_or_none()
    
    if not capsule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="胶囊不存在"
        )
    
    if capsule.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只能为自己的胶囊设置触发条件"
        )
    
    if capsule.status != CapsuleStatus.SEALED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="胶囊已解锁，无法设置触发条件"
        )
    
    new_trigger = TriggerCondition(**trigger_data.model_dump(exclude_unset=True))
    db.add(new_trigger)
    await db.commit()
    await db.refresh(new_trigger)
    
    return new_trigger


@router.get("/capsule/{capsule_id}", response_model=List[TriggerConditionResponse])
async def get_capsule_triggers(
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
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权查看此胶囊的触发条件"
        )
    
    query = select(TriggerCondition).where(TriggerCondition.capsule_id == capsule_id).order_by(TriggerCondition.created_at)
    result = await db.execute(query)
    triggers = result.scalars().all()
    
    return list(triggers)


@router.delete("/{trigger_id}")
async def delete_trigger_condition(
    trigger_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(
        select(TriggerCondition).options(selectinload(TriggerCondition.capsule)).where(TriggerCondition.id == trigger_id)
    )
    trigger = result.scalar_one_or_none()
    
    if not trigger:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="触发条件不存在"
        )
    
    if trigger.capsule.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只能删除自己胶囊的触发条件"
        )
    
    if trigger.capsule.status != CapsuleStatus.SEALED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="胶囊已解锁，无法删除触发条件"
        )
    
    await db.delete(trigger)
    await db.commit()
    
    return {"message": "触发条件已删除"}


@router.post("/check")
async def check_triggers(
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    steps: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = select(Capsule).options(
        selectinload(Capsule.trigger_conditions)
    ).where(
        Capsule.status == CapsuleStatus.SEALED,
        Capsule.recipient_id == current_user.id
    )
    
    result = await db.execute(query)
    capsules = result.scalars().all()
    
    unlocked_capsules = []
    
    for capsule in capsules:
        if not capsule.trigger_conditions:
            continue
        
        for condition in capsule.trigger_conditions:
            if not condition.is_active or condition.triggered_at:
                continue
            
            trigger_result = await TriggerService.check_single_condition(
                condition,
                user_lat=lat,
                user_lng=lng,
                current_steps=steps,
                current_time=datetime.utcnow()
            )
            
            if trigger_result.triggered:
                unlocked = await TriggerService.try_unlock_capsule(
                    db,
                    capsule,
                    current_user,
                    trigger_result,
                    user_lat=lat,
                    user_lng=lng,
                    current_steps=steps
                )
                
                if unlocked:
                    unlocked_capsules.append({
                        "capsule_id": capsule.id,
                        "title": capsule.title,
                        "trigger_type": trigger_result.trigger_type,
                        "details": trigger_result.details
                    })
                break
    
    return {
        "unlocked_capsules": unlocked_capsules,
        "count": len(unlocked_capsules)
    }
