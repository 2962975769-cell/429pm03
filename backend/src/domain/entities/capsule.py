from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any, TYPE_CHECKING

from .trigger_condition import TriggerCondition
from ..value_objects import (
    CapsuleStatus, TriggerCheckContext, TriggerResult,
    TriggerType, Location, LocationRadius, TimeRange, StepsThreshold, WeatherCondition
)
from ..events import AggregateRoot, CapsuleCreated, CapsuleUnlocked, TriggerActivated

if TYPE_CHECKING:
    from .user import User


@dataclass
class Capsule(AggregateRoot):
    id: Optional[int] = None
    
    title: str = ""
    description: Optional[str] = None
    
    owner_id: Optional[int] = None
    recipient_id: Optional[int] = None
    recipient_name: Optional[str] = None
    
    status: CapsuleStatus = CapsuleStatus.SEALED
    unlock_at: Optional[datetime] = None
    
    is_public: bool = False
    allow_reply: bool = True
    
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    _owner: Optional['User'] = field(default=None, init=False, repr=False)
    _recipient: Optional['User'] = field(default=None, init=False, repr=False)
    _trigger_conditions: List[TriggerCondition] = field(default_factory=list, init=False, repr=False)
    _media: List['Media'] = field(default_factory=list, init=False, repr=False)
    
    def __post_init__(self):
        super().__post_init__()
        if not self.title:
            raise ValueError("胶囊标题不能为空")
    
    @property
    def trigger_conditions(self) -> List[TriggerCondition]:
        return self._trigger_conditions.copy()
    
    @property
    def media(self) -> List['Media']:
        return self._media.copy()
    
    def set_owner(self, user: 'User') -> None:
        self._owner = user
        if self.owner_id is None:
            self.owner_id = user.id
    
    def set_recipient(self, user: 'User') -> None:
        self._recipient = user
        if self.recipient_id is None:
            self.recipient_id = user.id
    
    def add_trigger_condition(self, trigger: TriggerCondition) -> None:
        if self.status != CapsuleStatus.SEALED:
            raise ValueError("只能为封存状态的胶囊添加触发条件")
        
        if trigger.capsule_id is not None and trigger.capsule_id != self.id:
            raise ValueError("触发条件已属于其他胶囊")
        
        trigger.set_capsule(self)
        self._trigger_conditions.append(trigger)
    
    def remove_trigger_condition(self, trigger_id: int) -> None:
        if self.status != CapsuleStatus.SEALED:
            raise ValueError("只能为封存状态的胶囊移除触发条件")
        
        self._trigger_conditions = [
            t for t in self._trigger_conditions if t.id != trigger_id
        ]
    
    def add_media(self, media_item: 'Media') -> None:
        if self.status != CapsuleStatus.SEALED:
            raise ValueError("只能为封存状态的胶囊添加媒体")
        
        media_item.set_capsule(self)
        self._media.append(media_item)
        self._media.sort(key=lambda m: m.sort_order)
    
    def remove_media(self, media_id: int) -> None:
        if self.status != CapsuleStatus.SEALED:
            raise ValueError("只能为封存状态的胶囊移除媒体")
        
        self._media = [
            m for m in self._media if m.id != media_id
        ]
    
    def check_triggers(self, context: TriggerCheckContext) -> List[TriggerResult]:
        if self.status != CapsuleStatus.SEALED:
            return []
        
        results = []
        for trigger in self._trigger_conditions:
            if not trigger.is_active or trigger.triggered_at:
                continue
            
            result = trigger.check_with_details(context)
            if result.is_satisfied:
                results.append(result)
        
        return results
    
    def can_view(self, user_id: int) -> bool:
        if self.is_public:
            return True
        
        if self.owner_id == user_id:
            return True
        
        if self.recipient_id == user_id:
            if self.status == CapsuleStatus.UNLOCKED:
                return True
        
        return False
    
    def can_modify(self, user_id: int) -> bool:
        if self.owner_id != user_id:
            return False
        
        if self.status != CapsuleStatus.SEALED:
            return False
        
        return True
    
    def unlock(
        self,
        user_id: int,
        trigger_result: TriggerResult,
        context: Optional[TriggerCheckContext] = None
    ) -> None:
        if self.status != CapsuleStatus.SEALED:
            raise ValueError("胶囊已解锁或已过期，无法再次解锁")
        
        if self.recipient_id is not None and self.recipient_id != user_id:
            if self.owner_id != user_id:
                raise ValueError("只有胶囊所有者或接收者可以解锁")
        
        self.status = CapsuleStatus.UNLOCKED
        self.unlock_at = datetime.utcnow()
        self.updated_at = self.unlock_at
        
        for trigger in self._trigger_conditions:
            if trigger.is_active and not trigger.triggered_at:
                trigger.mark_triggered(self.unlock_at)
                
                from ..events import TriggerActivated
                self.register_event(TriggerActivated(
                    trigger_id=trigger.id or 0,
                    capsule_id=self.id or 0,
                    trigger_type=trigger.config.trigger_type.value,
                    activated_at=self.unlock_at
                ))
        
        from ..events import CapsuleUnlocked
        self.register_event(CapsuleUnlocked(
            capsule_id=self.id or 0,
            user_id=user_id,
            trigger_type=trigger_result.trigger_type.value if trigger_result.trigger_type else "unknown",
            trigger_details=trigger_result.details,
            location_lat=context.user_location.lat if context and context.user_location else None,
            location_lng=context.user_location.lng if context and context.user_location else None,
            weather_at_unlock=context.current_weather.value if context and context.current_weather else None,
            steps_at_unlock=context.current_steps if context else None
        ))
    
    def update_title(self, new_title: str) -> None:
        if not new_title or not new_title.strip():
            raise ValueError("胶囊标题不能为空")
        
        if self.status != CapsuleStatus.SEALED:
            raise ValueError("胶囊已解锁，无法修改标题")
        
        self.title = new_title.strip()
        self.updated_at = datetime.utcnow()
    
    def update_description(self, new_description: Optional[str]) -> None:
        if self.status != CapsuleStatus.SEALED:
            raise ValueError("胶囊已解锁，无法修改描述")
        
        self.description = new_description.strip() if new_description else None
        self.updated_at = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "owner_id": self.owner_id,
            "recipient_id": self.recipient_id,
            "recipient_name": self.recipient_name,
            "status": self.status.value,
            "unlock_at": self.unlock_at.isoformat() if self.unlock_at else None,
            "is_public": self.is_public,
            "allow_reply": self.allow_reply,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "trigger_conditions": [t.to_dict() for t in self._trigger_conditions],
            "media": [m.to_dict() for m in self._media]
        }
    
    @classmethod
    def create(
        cls,
        title: str,
        owner_id: int,
        description: Optional[str] = None,
        recipient_id: Optional[int] = None,
        recipient_name: Optional[str] = None,
        is_public: bool = False,
        allow_reply: bool = True
    ) -> 'Capsule':
        if not title or not title.strip():
            raise ValueError("胶囊标题不能为空")
        
        capsule = cls(
            title=title.strip(),
            description=description.strip() if description else None,
            owner_id=owner_id,
            recipient_id=recipient_id,
            recipient_name=recipient_name.strip() if recipient_name else None,
            is_public=is_public,
            allow_reply=allow_reply
        )
        
        from ..events import CapsuleCreated
        capsule.register_event(CapsuleCreated(
            capsule_id=0,
            owner_id=owner_id,
            title=title.strip(),
            recipient_id=recipient_id,
            recipient_name=recipient_name.strip() if recipient_name else None
        ))
        
        return capsule
    
    @classmethod
    def from_orm_model(cls, orm_model: Any, load_relations: bool = True) -> 'Capsule':
        from models.models import Capsule as ORMCapsule
        
        if not isinstance(orm_model, ORMCapsule):
            raise TypeError(f"期望 ORMCapsule，获得 {type(orm_model)}")
        
        capsule = cls(
            id=orm_model.id,
            title=orm_model.title,
            description=orm_model.description,
            owner_id=orm_model.owner_id,
            recipient_id=orm_model.recipient_id,
            recipient_name=orm_model.recipient_name,
            status=orm_model.status,
            unlock_at=orm_model.unlock_at,
            is_public=orm_model.is_public,
            allow_reply=orm_model.allow_reply,
            created_at=orm_model.created_at,
            updated_at=orm_model.updated_at
        )
        
        if load_relations:
            if hasattr(orm_model, 'trigger_conditions') and orm_model.trigger_conditions:
                from .trigger_condition import TriggerCondition
                for orm_trigger in orm_model.trigger_conditions:
                    trigger = TriggerCondition.from_orm_model(orm_trigger)
                    capsule._trigger_conditions.append(trigger)
            
            if hasattr(orm_model, 'media') and orm_model.media:
                from .media import Media
                for orm_media in orm_model.media:
                    media = Media.from_orm_model(orm_media)
                    capsule._media.append(media)
        
        return capsule


from .media import Media
