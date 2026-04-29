from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging

from domain import (
    User, Capsule, TriggerCondition, Media,
    TriggerType, WeatherCondition, CapsuleStatus, MediaType,
    Location, LocationRadius, TimeRange, StepsThreshold, TriggerConfig,
    TriggerCheckContext, TriggerResult,
    IUserRepository, ICapsuleRepository, ITriggerConditionRepository, IMediaRepository,
    CapsuleCreated, CapsuleUnlocked
)
from .uow import IUnitOfWork
from .events import IEventBus, get_event_bus

logger = logging.getLogger(__name__)


@dataclass
class CreateCapsuleCommand:
    title: str
    owner_id: int
    description: Optional[str] = None
    recipient_id: Optional[int] = None
    recipient_name: Optional[str] = None
    is_public: bool = False
    allow_reply: bool = True


@dataclass
class UpdateCapsuleCommand:
    capsule_id: int
    user_id: int
    title: Optional[str] = None
    description: Optional[str] = None


@dataclass
class AddTriggerCommand:
    capsule_id: int
    user_id: int
    trigger_type: TriggerType
    target_date: Optional[datetime] = None
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    location_name: Optional[str] = None
    location_radius: float = 100.0
    weather_condition: Optional[WeatherCondition] = None
    weather_time_start: Optional[int] = None
    weather_time_end: Optional[int] = None
    steps_threshold: Optional[int] = None
    combined_operator: str = "AND"


@dataclass
class CheckTriggersCommand:
    user_id: int
    user_lat: Optional[float] = None
    user_lng: Optional[float] = None
    current_weather: Optional[WeatherCondition] = None
    current_steps: Optional[int] = None


class UserService:
    
    def __init__(self, uow: IUnitOfWork, event_bus: Optional[IEventBus] = None):
        self._uow = uow
        self._event_bus = event_bus or get_event_bus()
    
    async def get_or_create_user(
        self,
        openid: str,
        session_key: Optional[str] = None,
        unionid: Optional[str] = None
    ) -> User:
        existing_user = await self._uow.users.get_by_openid(openid)
        
        if existing_user:
            if session_key:
                existing_user.session_key = session_key
            if unionid:
                existing_user.unionid = unionid
            
            existing_user.mark_logged_in()
            await self._uow.update(existing_user)
            
            await self._uow.commit()
            await self._event_bus.publish_all(existing_user.pull_events())
            
            return existing_user
        
        new_user = User.create(
            openid=openid,
            session_key=session_key,
            unionid=unionid
        )
        
        new_user.mark_logged_in()
        await self._uow.users.add(new_user)
        
        await self._uow.commit()
        await self._event_bus.publish_all(new_user.pull_events())
        
        return new_user
    
    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        return await self._uow.users.get_by_id(user_id)
    
    async def update_profile(
        self,
        user_id: int,
        nickname: Optional[str] = None,
        avatar_url: Optional[str] = None
    ) -> User:
        user = await self._uow.users.get_by_id(user_id)
        if not user:
            raise ValueError(f"用户不存在: {user_id}")
        
        user.update_profile(nickname=nickname, avatar_url=avatar_url)
        await self._uow.users.update(user)
        
        await self._uow.commit()
        await self._event_bus.publish_all(user.pull_events())
        
        return user


class CapsuleService:
    
    def __init__(self, uow: IUnitOfWork, event_bus: Optional[IEventBus] = None):
        self._uow = uow
        self._event_bus = event_bus or get_event_bus()
    
    async def create_capsule(self, command: CreateCapsuleCommand) -> Capsule:
        user = await self._uow.users.get_by_id(command.owner_id)
        if not user:
            raise ValueError(f"用户不存在: {command.owner_id}")
        
        capsule = Capsule.create(
            title=command.title,
            owner_id=command.owner_id,
            description=command.description,
            recipient_id=command.recipient_id,
            recipient_name=command.recipient_name,
            is_public=command.is_public,
            allow_reply=command.allow_reply
        )
        
        await self._uow.capsules.add(capsule)
        
        await self._uow.commit()
        await self._event_bus.publish_all(capsule.pull_events())
        
        return capsule
    
    async def get_capsule(self, capsule_id: int, user_id: int) -> Optional[Capsule]:
        capsule = await self._uow.capsules.get_by_id_with_relations(capsule_id)
        if not capsule:
            return None
        
        if not capsule.can_view(user_id):
            raise ValueError("无权查看此胶囊")
        
        return capsule
    
    async def get_user_capsules(self, user_id: int, status: Optional[CapsuleStatus] = None) -> List[Capsule]:
        owned = await self._uow.capsules.get_by_owner_id(user_id)
        received = await self._uow.capsules.get_by_recipient_id(user_id)
        
        all_capsules = owned + received
        
        if status:
            all_capsules = [c for c in all_capsules if c.status == status]
        
        all_capsules.sort(key=lambda c: c.created_at, reverse=True)
        
        return all_capsules
    
    async def update_capsule(self, command: UpdateCapsuleCommand) -> Capsule:
        capsule = await self._uow.capsules.get_by_id(command.capsule_id)
        if not capsule:
            raise ValueError(f"胶囊不存在: {command.capsule_id}")
        
        if not capsule.can_modify(command.user_id):
            raise ValueError("无权修改此胶囊")
        
        if command.title:
            capsule.update_title(command.title)
        
        if command.description is not None:
            capsule.update_description(command.description)
        
        await self._uow.capsules.update(capsule)
        
        await self._uow.commit()
        await self._event_bus.publish_all(capsule.pull_events())
        
        return capsule
    
    async def delete_capsule(self, capsule_id: int, user_id: int) -> None:
        capsule = await self._uow.capsules.get_by_id(capsule_id)
        if not capsule:
            raise ValueError(f"胶囊不存在: {capsule_id}")
        
        if not capsule.can_modify(user_id):
            raise ValueError("无权删除此胶囊")
        
        await self._uow.media.delete_by_capsule_id(capsule_id)
        await self._uow.capsules.delete(capsule)
        
        await self._uow.commit()


class TriggerService:
    
    def __init__(self, uow: IUnitOfWork, event_bus: Optional[IEventBus] = None):
        self._uow = uow
        self._event_bus = event_bus or get_event_bus()
    
    async def add_trigger(self, command: AddTriggerCommand) -> TriggerCondition:
        capsule = await self._uow.capsules.get_by_id(command.capsule_id)
        if not capsule:
            raise ValueError(f"胶囊不存在: {command.capsule_id}")
        
        if capsule.owner_id != command.user_id:
            raise ValueError("只能为自己的胶囊添加触发条件")
        
        if capsule.status != CapsuleStatus.SEALED:
            raise ValueError("胶囊已解锁，无法添加触发条件")
        
        location = None
        if command.location_lat is not None and command.location_lng is not None:
            location = Location(
                lat=command.location_lat,
                lng=command.location_lng,
                name=command.location_name
            )
        
        location_radius = None
        if command.location_radius:
            location_radius = LocationRadius(radius_meters=command.location_radius)
        
        time_range = None
        if command.weather_time_start is not None or command.weather_time_end is not None:
            time_range = TimeRange(
                start_hour=command.weather_time_start,
                end_hour=command.weather_time_end
            )
        
        steps_threshold = None
        if command.steps_threshold:
            steps_threshold = StepsThreshold(steps=command.steps_threshold)
        
        trigger = TriggerCondition.create(
            trigger_type=command.trigger_type,
            capsule_id=command.capsule_id,
            target_date=command.target_date,
            location=location,
            location_radius=location_radius,
            weather_condition=command.weather_condition,
            time_range=time_range,
            steps_threshold=steps_threshold,
            combined_operator=command.combined_operator
        )
        
        await self._uow.trigger_conditions.add(trigger)
        
        await self._uow.commit()
        await self._event_bus.publish_all(trigger.pull_events())
        
        return trigger
    
    async def get_capsule_triggers(self, capsule_id: int) -> List[TriggerCondition]:
        return await self._uow.trigger_conditions.get_by_capsule_id(capsule_id)
    
    async def check_triggers(self, command: CheckTriggersCommand) -> List[Dict[str, Any]]:
        sealed_capsules = await self._uow.capsules.get_sealed_capsules_for_recipient(command.user_id)
        
        if not sealed_capsules:
            return []
        
        user_location = None
        if command.user_lat is not None and command.user_lng is not None:
            user_location = Location(lat=command.user_lat, lng=command.user_lng)
        
        context = TriggerCheckContext.create(
            user_location=user_location,
            current_weather=command.current_weather,
            current_steps=command.current_steps
        )
        
        unlocked_capsules = []
        
        for capsule in sealed_capsules:
            trigger_results = capsule.check_triggers(context)
            
            if trigger_results:
                result = trigger_results[0]
                
                try:
                    capsule.unlock(
                        user_id=command.user_id,
                        trigger_result=result,
                        context=context
                    )
                    
                    await self._uow.capsules.update(capsule)
                    
                    unlocked_capsules.append({
                        "capsule_id": capsule.id,
                        "title": capsule.title,
                        "trigger_type": result.trigger_type.value if result.trigger_type else "unknown",
                        "details": result.details
                    })
                    
                except Exception as e:
                    logger.error(f"解锁胶囊失败: {capsule.id}, error: {str(e)}", exc_info=True)
        
        if unlocked_capsules:
            await self._uow.commit()
            
            for capsule in sealed_capsules:
                if capsule.status == CapsuleStatus.UNLOCKED:
                    await self._event_bus.publish_all(capsule.pull_events())
        
        return unlocked_capsules


class MediaService:
    
    def __init__(self, uow: IUnitOfWork, event_bus: Optional[IEventBus] = None):
        self._uow = uow
        self._event_bus = event_bus or get_event_bus()
    
    async def add_text_media(
        self,
        capsule_id: int,
        user_id: int,
        content: str,
        sort_order: int = 0
    ) -> Media:
        capsule = await self._uow.capsules.get_by_id(capsule_id)
        if not capsule:
            raise ValueError(f"胶囊不存在: {capsule_id}")
        
        if capsule.owner_id != user_id:
            raise ValueError("只能为自己的胶囊添加媒体")
        
        if capsule.status != CapsuleStatus.SEALED:
            raise ValueError("胶囊已解锁，无法添加媒体")
        
        media = Media.create_text(
            content=content,
            capsule_id=capsule_id,
            sort_order=sort_order
        )
        
        await self._uow.media.add(media)
        
        await self._uow.commit()
        await self._event_bus.publish_all(media.pull_events())
        
        return media
    
    async def add_file_media(
        self,
        capsule_id: int,
        user_id: int,
        media_type: MediaType,
        file_path: str,
        file_name: str,
        file_size: Optional[int] = None,
        mime_type: Optional[str] = None,
        duration: Optional[int] = None,
        sort_order: int = 0
    ) -> Media:
        capsule = await self._uow.capsules.get_by_id(capsule_id)
        if not capsule:
            raise ValueError(f"胶囊不存在: {capsule_id}")
        
        if capsule.owner_id != user_id:
            raise ValueError("只能为自己的胶囊添加媒体")
        
        if capsule.status != CapsuleStatus.SEALED:
            raise ValueError("胶囊已解锁，无法添加媒体")
        
        media = Media.create_file(
            media_type=media_type,
            file_path=file_path,
            file_name=file_name,
            capsule_id=capsule_id,
            file_size=file_size,
            mime_type=mime_type,
            duration=duration,
            sort_order=sort_order
        )
        
        await self._uow.media.add(media)
        
        await self._uow.commit()
        await self._event_bus.publish_all(media.pull_events())
        
        return media
    
    async def get_capsule_media(self, capsule_id: int) -> List[Media]:
        return await self._uow.media.get_by_capsule_id(capsule_id)
    
    async def delete_media(self, media_id: int, user_id: int) -> None:
        media = await self._uow.media.get_by_id(media_id)
        if not media:
            raise ValueError(f"媒体不存在: {media_id}")
        
        capsule = await self._uow.capsules.get_by_id(media.capsule_id)
        if not capsule:
            raise ValueError(f"关联的胶囊不存在")
        
        if capsule.owner_id != user_id:
            raise ValueError("只能删除自己胶囊的媒体")
        
        if capsule.status != CapsuleStatus.SEALED:
            raise ValueError("胶囊已解锁，无法删除媒体")
        
        await self._uow.media.delete(media)
        await self._uow.commit()
