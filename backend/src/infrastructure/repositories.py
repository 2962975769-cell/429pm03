from __future__ import annotations

from typing import Optional, List, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload

from domain import (
    IUserRepository, ICapsuleRepository, ITriggerConditionRepository, IMediaRepository,
    User, Capsule, TriggerCondition, Media,
    CapsuleStatus
)


class SQLAlchemyUserRepository(IUserRepository):
    
    def __init__(self, session: AsyncSession):
        self._session = session
    
    async def get_by_id(self, entity_id: int) -> Optional[User]:
        from models.models import User as ORMUser
        
        result = await self._session.execute(
            select(ORMUser).where(ORMUser.id == entity_id)
        )
        orm_user = result.scalar_one_or_none()
        
        if orm_user:
            return User.from_orm_model(orm_user)
        return None
    
    async def get_all(self) -> List[User]:
        from models.models import User as ORMUser
        
        result = await self._session.execute(select(ORMUser))
        orm_users = result.scalars().all()
        
        return [User.from_orm_model(u) for u in orm_users]
    
    async def add(self, entity: User) -> User:
        from models.models import User as ORMUser
        
        orm_user = ORMUser(
            openid=entity.openid,
            session_key=entity.session_key,
            unionid=entity.unionid,
            nickname=entity.nickname,
            avatar_url=entity.avatar_url,
            role=entity.role,
            is_active=entity.is_active,
            created_at=entity.created_at,
            updated_at=entity.updated_at
        )
        
        self._session.add(orm_user)
        await self._session.flush()
        await self._session.refresh(orm_user)
        
        entity.id = orm_user.id
        entity.created_at = orm_user.created_at
        entity.updated_at = orm_user.updated_at
        
        return entity
    
    async def update(self, entity: User) -> User:
        from models.models import User as ORMUser
        
        result = await self._session.execute(
            select(ORMUser).where(ORMUser.id == entity.id)
        )
        orm_user = result.scalar_one_or_none()
        
        if not orm_user:
            raise ValueError(f"用户不存在: {entity.id}")
        
        orm_user.nickname = entity.nickname
        orm_user.avatar_url = entity.avatar_url
        orm_user.session_key = entity.session_key
        orm_user.unionid = entity.unionid
        orm_user.role = entity.role
        orm_user.is_active = entity.is_active
        orm_user.updated_at = entity.updated_at
        
        await self._session.flush()
        
        return entity
    
    async def delete(self, entity: User) -> None:
        from models.models import User as ORMUser
        
        result = await self._session.execute(
            select(ORMUser).where(ORMUser.id == entity.id)
        )
        orm_user = result.scalar_one_or_none()
        
        if orm_user:
            await self._session.delete(orm_user)
            await self._session.flush()
    
    async def get_by_openid(self, openid: str) -> Optional[User]:
        from models.models import User as ORMUser
        
        result = await self._session.execute(
            select(ORMUser).where(ORMUser.openid == openid)
        )
        orm_user = result.scalar_one_or_none()
        
        if orm_user:
            return User.from_orm_model(orm_user)
        return None
    
    async def get_by_unionid(self, unionid: str) -> Optional[User]:
        from models.models import User as ORMUser
        
        result = await self._session.execute(
            select(ORMUser).where(ORMUser.unionid == unionid)
        )
        orm_user = result.scalar_one_or_none()
        
        if orm_user:
            return User.from_orm_model(orm_user)
        return None


class SQLAlchemyCapsuleRepository(ICapsuleRepository):
    
    def __init__(self, session: AsyncSession):
        self._session = session
    
    async def get_by_id(self, entity_id: int) -> Optional[Capsule]:
        from models.models import Capsule as ORMCapsule
        
        result = await self._session.execute(
            select(ORMCapsule).where(ORMCapsule.id == entity_id)
        )
        orm_capsule = result.scalar_one_or_none()
        
        if orm_capsule:
            return Capsule.from_orm_model(orm_capsule, load_relations=False)
        return None
    
    async def get_all(self) -> List[Capsule]:
        from models.models import Capsule as ORMCapsule
        
        result = await self._session.execute(
            select(ORMCapsule).order_by(ORMCapsule.created_at.desc())
        )
        orm_capsules = result.scalars().all()
        
        return [Capsule.from_orm_model(c, load_relations=False) for c in orm_capsules]
    
    async def add(self, entity: Capsule) -> Capsule:
        from models.models import Capsule as ORMCapsule
        
        orm_capsule = ORMCapsule(
            title=entity.title,
            description=entity.description,
            owner_id=entity.owner_id,
            recipient_id=entity.recipient_id,
            recipient_name=entity.recipient_name,
            status=entity.status,
            unlock_at=entity.unlock_at,
            is_public=entity.is_public,
            allow_reply=entity.allow_reply,
            created_at=entity.created_at,
            updated_at=entity.updated_at
        )
        
        self._session.add(orm_capsule)
        await self._session.flush()
        await self._session.refresh(orm_capsule)
        
        entity.id = orm_capsule.id
        entity.created_at = orm_capsule.created_at
        entity.updated_at = orm_capsule.updated_at
        
        return entity
    
    async def update(self, entity: Capsule) -> Capsule:
        from models.models import Capsule as ORMCapsule
        
        result = await self._session.execute(
            select(ORMCapsule).where(ORMCapsule.id == entity.id)
        )
        orm_capsule = result.scalar_one_or_none()
        
        if not orm_capsule:
            raise ValueError(f"胶囊不存在: {entity.id}")
        
        orm_capsule.title = entity.title
        orm_capsule.description = entity.description
        orm_capsule.recipient_name = entity.recipient_name
        orm_capsule.status = entity.status
        orm_capsule.unlock_at = entity.unlock_at
        orm_capsule.is_public = entity.is_public
        orm_capsule.allow_reply = entity.allow_reply
        orm_capsule.updated_at = entity.updated_at
        
        await self._session.flush()
        
        return entity
    
    async def delete(self, entity: Capsule) -> None:
        from models.models import Capsule as ORMCapsule
        
        result = await self._session.execute(
            select(ORMCapsule).where(ORMCapsule.id == entity.id)
        )
        orm_capsule = result.scalar_one_or_none()
        
        if orm_capsule:
            await self._session.delete(orm_capsule)
            await self._session.flush()
    
    async def get_by_owner_id(self, owner_id: int, include_relations: bool = True) -> List[Capsule]:
        from models.models import Capsule as ORMCapsule
        
        query = select(ORMCapsule).where(ORMCapsule.owner_id == owner_id)
        
        if include_relations:
            query = query.options(
                selectinload(ORMCapsule.trigger_conditions),
                selectinload(ORMCapsule.media)
            )
        
        query = query.order_by(ORMCapsule.created_at.desc())
        
        result = await self._session.execute(query)
        orm_capsules = result.scalars().unique().all()
        
        return [Capsule.from_orm_model(c, load_relations=include_relations) for c in orm_capsules]
    
    async def get_by_recipient_id(self, recipient_id: int, include_relations: bool = True) -> List[Capsule]:
        from models.models import Capsule as ORMCapsule
        
        query = select(ORMCapsule).where(ORMCapsule.recipient_id == recipient_id)
        
        if include_relations:
            query = query.options(
                selectinload(ORMCapsule.trigger_conditions),
                selectinload(ORMCapsule.media)
            )
        
        query = query.order_by(ORMCapsule.created_at.desc())
        
        result = await self._session.execute(query)
        orm_capsules = result.scalars().unique().all()
        
        return [Capsule.from_orm_model(c, load_relations=include_relations) for c in orm_capsules]
    
    async def get_sealed_capsules_for_recipient(
        self,
        recipient_id: int,
        include_relations: bool = True
    ) -> List[Capsule]:
        from models.models import Capsule as ORMCapsule
        
        query = select(ORMCapsule).where(
            and_(
                ORMCapsule.recipient_id == recipient_id,
                ORMCapsule.status == CapsuleStatus.SEALED
            )
        )
        
        if include_relations:
            query = query.options(
                selectinload(ORMCapsule.trigger_conditions),
                selectinload(ORMCapsule.media)
            )
        
        result = await self._session.execute(query)
        orm_capsules = result.scalars().unique().all()
        
        return [Capsule.from_orm_model(c, load_relations=include_relations) for c in orm_capsules]
    
    async def get_by_id_with_relations(self, capsule_id: int) -> Optional[Capsule]:
        from models.models import Capsule as ORMCapsule
        
        query = select(ORMCapsule).options(
            selectinload(ORMCapsule.trigger_conditions),
            selectinload(ORMCapsule.media)
        ).where(ORMCapsule.id == capsule_id)
        
        result = await self._session.execute(query)
        orm_capsule = result.scalar_one_or_none()
        
        if orm_capsule:
            return Capsule.from_orm_model(orm_capsule, load_relations=True)
        return None


class SQLAlchemyTriggerConditionRepository(ITriggerConditionRepository):
    
    def __init__(self, session: AsyncSession):
        self._session = session
    
    async def get_by_id(self, entity_id: int) -> Optional[TriggerCondition]:
        from models.models import TriggerCondition as ORMTriggerCondition
        
        result = await self._session.execute(
            select(ORMTriggerCondition).where(ORMTriggerCondition.id == entity_id)
        )
        orm_trigger = result.scalar_one_or_none()
        
        if orm_trigger:
            return TriggerCondition.from_orm_model(orm_trigger)
        return None
    
    async def get_all(self) -> List[TriggerCondition]:
        from models.models import TriggerCondition as ORMTriggerCondition
        
        result = await self._session.execute(select(ORMTriggerCondition))
        orm_triggers = result.scalars().all()
        
        return [TriggerCondition.from_orm_model(t) for t in orm_triggers]
    
    async def add(self, entity: TriggerCondition) -> TriggerCondition:
        from models.models import TriggerCondition as ORMTriggerCondition
        
        orm_trigger = ORMTriggerCondition(
            capsule_id=entity.capsule_id,
            trigger_type=entity.config.trigger_type,
            is_combined=entity.config.trigger_type == "combined",
            combined_operator=entity.config.combined_operator,
            target_date=entity.config.target_date,
            location_lat=entity.config.location.lat if entity.config.location else None,
            location_lng=entity.config.location.lng if entity.config.location else None,
            location_radius=entity.config.location_radius.radius_meters if entity.config.location_radius else None,
            location_name=entity.config.location.name if entity.config.location else None,
            weather_condition=entity.config.weather_condition,
            weather_time_start=entity.config.time_range.start_hour if entity.config.time_range else None,
            weather_time_end=entity.config.time_range.end_hour if entity.config.time_range else None,
            steps_threshold=entity.config.steps_threshold.steps if entity.config.steps_threshold else None,
            is_active=entity.is_active,
            triggered_at=entity.triggered_at,
            created_at=entity.created_at
        )
        
        self._session.add(orm_trigger)
        await self._session.flush()
        await self._session.refresh(orm_trigger)
        
        entity.id = orm_trigger.id
        entity.created_at = orm_trigger.created_at
        
        return entity
    
    async def update(self, entity: TriggerCondition) -> TriggerCondition:
        from models.models import TriggerCondition as ORMTriggerCondition
        
        result = await self._session.execute(
            select(ORMTriggerCondition).where(ORMTriggerCondition.id == entity.id)
        )
        orm_trigger = result.scalar_one_or_none()
        
        if not orm_trigger:
            raise ValueError(f"触发条件不存在: {entity.id}")
        
        orm_trigger.trigger_type = entity.config.trigger_type
        orm_trigger.is_active = entity.is_active
        orm_trigger.triggered_at = entity.triggered_at
        
        await self._session.flush()
        
        return entity
    
    async def delete(self, entity: TriggerCondition) -> None:
        from models.models import TriggerCondition as ORMTriggerCondition
        
        result = await self._session.execute(
            select(ORMTriggerCondition).where(ORMTriggerCondition.id == entity.id)
        )
        orm_trigger = result.scalar_one_or_none()
        
        if orm_trigger:
            await self._session.delete(orm_trigger)
            await self._session.flush()
    
    async def get_by_capsule_id(self, capsule_id: int) -> List[TriggerCondition]:
        from models.models import TriggerCondition as ORMTriggerCondition
        
        result = await self._session.execute(
            select(ORMTriggerCondition)
            .where(ORMTriggerCondition.capsule_id == capsule_id)
            .order_by(ORMTriggerCondition.created_at)
        )
        orm_triggers = result.scalars().all()
        
        return [TriggerCondition.from_orm_model(t) for t in orm_triggers]
    
    async def get_active_by_capsule_id(self, capsule_id: int) -> List[TriggerCondition]:
        from models.models import TriggerCondition as ORMTriggerCondition
        
        result = await self._session.execute(
            select(ORMTriggerCondition)
            .where(
                and_(
                    ORMTriggerCondition.capsule_id == capsule_id,
                    ORMTriggerCondition.is_active == True,
                    ORMTriggerCondition.triggered_at == None
                )
            )
            .order_by(ORMTriggerCondition.created_at)
        )
        orm_triggers = result.scalars().all()
        
        return [TriggerCondition.from_orm_model(t) for t in orm_triggers]


class SQLAlchemyMediaRepository(IMediaRepository):
    
    def __init__(self, session: AsyncSession):
        self._session = session
    
    async def get_by_id(self, entity_id: int) -> Optional[Media]:
        from models.models import Media as ORMMedia
        
        result = await self._session.execute(
            select(ORMMedia).where(ORMMedia.id == entity_id)
        )
        orm_media = result.scalar_one_or_none()
        
        if orm_media:
            return Media.from_orm_model(orm_media)
        return None
    
    async def get_all(self) -> List[Media]:
        from models.models import Media as ORMMedia
        
        result = await self._session.execute(select(ORMMedia))
        orm_medias = result.scalars().all()
        
        return [Media.from_orm_model(m) for m in orm_medias]
    
    async def add(self, entity: Media) -> Media:
        from models.models import Media as ORMMedia
        
        orm_media = ORMMedia(
            capsule_id=entity.capsule_id,
            media_type=entity.media_type,
            content=entity.content,
            file_path=entity.file_path,
            file_name=entity.file_name,
            file_size=entity.file_size,
            mime_type=entity.mime_type,
            duration=entity.duration,
            thumbnail_path=entity.thumbnail_path,
            sort_order=entity.sort_order,
            created_at=entity.created_at
        )
        
        self._session.add(orm_media)
        await self._session.flush()
        await self._session.refresh(orm_media)
        
        entity.id = orm_media.id
        entity.created_at = orm_media.created_at
        
        return entity
    
    async def update(self, entity: Media) -> Media:
        from models.models import Media as ORMMedia
        
        result = await self._session.execute(
            select(ORMMedia).where(ORMMedia.id == entity.id)
        )
        orm_media = result.scalar_one_or_none()
        
        if not orm_media:
            raise ValueError(f"媒体不存在: {entity.id}")
        
        orm_media.content = entity.content
        orm_media.sort_order = entity.sort_order
        
        await self._session.flush()
        
        return entity
    
    async def delete(self, entity: Media) -> None:
        from models.models import Media as ORMMedia
        
        result = await self._session.execute(
            select(ORMMedia).where(ORMMedia.id == entity.id)
        )
        orm_media = result.scalar_one_or_none()
        
        if orm_media:
            await self._session.delete(orm_media)
            await self._session.flush()
    
    async def get_by_capsule_id(self, capsule_id: int) -> List[Media]:
        from models.models import Media as ORMMedia
        
        result = await self._session.execute(
            select(ORMMedia)
            .where(ORMMedia.capsule_id == capsule_id)
            .order_by(ORMMedia.sort_order)
        )
        orm_medias = result.scalars().all()
        
        return [Media.from_orm_model(m) for m in orm_medias]
    
    async def delete_by_capsule_id(self, capsule_id: int) -> None:
        from models.models import Media as ORMMedia
        from sqlalchemy import delete
        
        await self._session.execute(
            delete(ORMMedia).where(ORMMedia.capsule_id == capsule_id)
        )
        await self._session.flush()
