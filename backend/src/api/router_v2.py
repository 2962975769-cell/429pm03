from __future__ import annotations

from typing import Optional
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from models import get_db
from src import (
    IUnitOfWork,
    UserService, CapsuleService, TriggerService, MediaService,
    CreateCapsuleCommand, UpdateCapsuleCommand, AddTriggerCommand, CheckTriggersCommand,
    TriggerType, WeatherCondition, CapsuleStatus, MediaType,
    get_wechat_service
)
from src.di import get_container, init_container
from schemas.auth import Token, WeChatLogin
from schemas.user import UserResponse, UserUpdate
from schemas.capsule import CapsuleResponse, CapsuleCreate, CapsuleDetailResponse
from schemas.trigger import TriggerConditionCreate, TriggerConditionResponse
from schemas.media import MediaCreate, MediaResponse
from config import settings
from services.auth import create_access_token

router = APIRouter(prefix="/api/v1")


@router.post("/auth/login", response_model=Token)
async def wechat_login_v2(
    login_data: WeChatLogin,
    db: AsyncSession = Depends(get_db)
):
    wechat_service = get_wechat_service()
    session = await wechat_service.get_session(login_data.code)
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="微信登录失败，请稍后重试"
        )
    
    container = get_container()
    async with container.get_unit_of_work() as uow:
        user_service = UserService(uow=uow)
        
        user = await user_service.get_or_create_user(
            openid=session.openid,
            session_key=session.session_key,
            unionid=session.unionid
        )
    
    access_token = create_access_token(
        user_id=user.id,
        openid=user.openid,
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    
    return Token(
        access_token=access_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )


@router.get("/users/me", response_model=UserResponse)
async def get_current_user_v2(
    current_user_id: int = Depends(lambda: 1)
):
    container = get_container()
    async with container.get_unit_of_work() as uow:
        user_service = UserService(uow=uow)
        user = await user_service.get_user_by_id(current_user_id)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在"
            )
        
        return UserResponse.model_validate(user.to_dict())


@router.put("/users/me", response_model=UserResponse)
async def update_current_user_v2(
    user_update: UserUpdate,
    current_user_id: int = Depends(lambda: 1)
):
    container = get_container()
    async with container.get_unit_of_work() as uow:
        user_service = UserService(uow=uow)
        
        user = await user_service.update_profile(
            user_id=current_user_id,
            nickname=user_update.nickname,
            avatar_url=user_update.avatar_url
        )
        
        return UserResponse.model_validate(user.to_dict())


@router.get("/capsules", response_model=list[CapsuleResponse])
async def list_capsules_v2(
    status: Optional[str] = None,
    current_user_id: int = Depends(lambda: 1)
):
    container = get_container()
    async with container.get_unit_of_work() as uow:
        capsule_service = CapsuleService(uow=uow)
        
        capsule_status = None
        if status:
            try:
                capsule_status = CapsuleStatus(status)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"无效的胶囊状态: {status}"
                )
        
        capsules = await capsule_service.get_user_capsules(
            user_id=current_user_id,
            status=capsule_status
        )
        
        return [CapsuleResponse.model_validate(c.to_dict()) for c in capsules]


@router.post("/capsules", response_model=CapsuleResponse)
async def create_capsule_v2(
    capsule_data: CapsuleCreate,
    current_user_id: int = Depends(lambda: 1)
):
    container = get_container()
    async with container.get_unit_of_work() as uow:
        capsule_service = CapsuleService(uow=uow)
        
        command = CreateCapsuleCommand(
            title=capsule_data.title,
            owner_id=current_user_id,
            description=capsule_data.description,
            recipient_id=capsule_data.recipient_id,
            recipient_name=capsule_data.recipient_name,
            is_public=capsule_data.is_public,
            allow_reply=capsule_data.allow_reply
        )
        
        capsule = await capsule_service.create_capsule(command)
        
        return CapsuleResponse.model_validate(capsule.to_dict())


@router.get("/capsules/{capsule_id}", response_model=CapsuleDetailResponse)
async def get_capsule_detail_v2(
    capsule_id: int,
    current_user_id: int = Depends(lambda: 1)
):
    container = get_container()
    async with container.get_unit_of_work() as uow:
        capsule_service = CapsuleService(uow=uow)
        
        try:
            capsule = await capsule_service.get_capsule(
                capsule_id=capsule_id,
                user_id=current_user_id
            )
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=str(e)
            )
        
        if not capsule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="胶囊不存在"
            )
        
        capsule_dict = capsule.to_dict()
        
        return CapsuleDetailResponse(
            **CapsuleResponse.model_validate(capsule_dict).model_dump(),
            media=capsule_dict.get("media", []),
            trigger_conditions=capsule_dict.get("trigger_conditions", [])
        )


@router.delete("/capsules/{capsule_id}")
async def delete_capsule_v2(
    capsule_id: int,
    current_user_id: int = Depends(lambda: 1)
):
    container = get_container()
    async with container.get_unit_of_work() as uow:
        capsule_service = CapsuleService(uow=uow)
        
        try:
            await capsule_service.delete_capsule(
                capsule_id=capsule_id,
                user_id=current_user_id
            )
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        
        return {"message": "胶囊已删除"}


@router.post("/triggers", response_model=TriggerConditionResponse)
async def create_trigger_v2(
    trigger_data: TriggerConditionCreate,
    current_user_id: int = Depends(lambda: 1)
):
    container = get_container()
    async with container.get_unit_of_work() as uow:
        trigger_service = TriggerService(uow=uow)
        
        weather_condition = None
        if trigger_data.weather_condition:
            if isinstance(trigger_data.weather_condition, str):
                try:
                    weather_condition = WeatherCondition(trigger_data.weather_condition)
                except ValueError:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"无效的天气条件: {trigger_data.weather_condition}"
                    )
            else:
                weather_condition = trigger_data.weather_condition
        
        trigger_type = trigger_data.trigger_type
        if isinstance(trigger_type, str):
            try:
                trigger_type = TriggerType(trigger_type)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"无效的触发类型: {trigger_data.trigger_type}"
                )
        
        command = AddTriggerCommand(
            capsule_id=trigger_data.capsule_id,
            user_id=current_user_id,
            trigger_type=trigger_type,
            target_date=trigger_data.target_date,
            location_lat=trigger_data.location_lat,
            location_lng=trigger_data.location_lng,
            location_name=trigger_data.location_name,
            location_radius=trigger_data.location_radius or 100.0,
            weather_condition=weather_condition,
            weather_time_start=trigger_data.weather_time_start,
            weather_time_end=trigger_data.weather_time_end,
            steps_threshold=trigger_data.steps_threshold,
            combined_operator=trigger_data.combined_operator or "AND"
        )
        
        try:
            trigger = await trigger_service.add_trigger(command)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        
        return TriggerConditionResponse.model_validate(trigger.to_dict())


@router.get("/triggers/capsule/{capsule_id}", response_model=list[TriggerConditionResponse])
async def get_capsule_triggers_v2(
    capsule_id: int,
    current_user_id: int = Depends(lambda: 1)
):
    container = get_container()
    async with container.get_unit_of_work() as uow:
        trigger_service = TriggerService(uow=uow)
        
        triggers = await trigger_service.get_capsule_triggers(capsule_id)
        
        return [TriggerConditionResponse.model_validate(t.to_dict()) for t in triggers]


@router.post("/triggers/check")
async def check_triggers_v2(
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    steps: Optional[int] = None,
    current_user_id: int = Depends(lambda: 1)
):
    container = get_container()
    async with container.get_unit_of_work() as uow:
        trigger_service = TriggerService(uow=uow)
        
        command = CheckTriggersCommand(
            user_id=current_user_id,
            user_lat=lat,
            user_lng=lng,
            current_weather=None,
            current_steps=steps
        )
        
        unlocked = await trigger_service.check_triggers(command)
        
        return {
            "unlocked_capsules": unlocked,
            "count": len(unlocked)
        }
