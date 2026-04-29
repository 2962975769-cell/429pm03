from __future__ import annotations

from abc import ABC
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any, List
from uuid import uuid4


class DomainEvent(ABC):
    event_id: str
    occurred_on: datetime
    
    def __init__(self):
        self.event_id = str(uuid4())
        self.occurred_on = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_type": self.__class__.__name__,
            "occurred_on": self.occurred_on.isoformat()
        }


@dataclass
class CapsuleCreated(DomainEvent):
    capsule_id: int
    owner_id: int
    title: str
    recipient_id: Optional[int] = None
    recipient_name: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        base = super().to_dict()
        base.update({
            "capsule_id": self.capsule_id,
            "owner_id": self.owner_id,
            "title": self.title,
            "recipient_id": self.recipient_id,
            "recipient_name": self.recipient_name
        })
        return base


@dataclass
class CapsuleUnlocked(DomainEvent):
    capsule_id: int
    user_id: int
    trigger_type: str
    trigger_details: Dict[str, Any]
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    weather_at_unlock: Optional[str] = None
    steps_at_unlock: Optional[int] = None
    
    def to_dict(self) -> Dict[str, Any]:
        base = super().to_dict()
        base.update({
            "capsule_id": self.capsule_id,
            "user_id": self.user_id,
            "trigger_type": self.trigger_type,
            "trigger_details": self.trigger_details,
            "location_lat": self.location_lat,
            "location_lng": self.location_lng,
            "weather_at_unlock": self.weather_at_unlock,
            "steps_at_unlock": self.steps_at_unlock
        })
        return base


@dataclass
class TriggerConditionCreated(DomainEvent):
    trigger_id: int
    capsule_id: int
    trigger_type: str
    
    def to_dict(self) -> Dict[str, Any]:
        base = super().to_dict()
        base.update({
            "trigger_id": self.trigger_id,
            "capsule_id": self.capsule_id,
            "trigger_type": self.trigger_type
        })
        return base


@dataclass
class TriggerActivated(DomainEvent):
    trigger_id: int
    capsule_id: int
    trigger_type: str
    activated_at: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        base = super().to_dict()
        base.update({
            "trigger_id": self.trigger_id,
            "capsule_id": self.capsule_id,
            "trigger_type": self.trigger_type,
            "activated_at": self.activated_at.isoformat()
        })
        return base


@dataclass
class MediaAdded(DomainEvent):
    media_id: int
    capsule_id: int
    media_type: str
    
    def to_dict(self) -> Dict[str, Any]:
        base = super().to_dict()
        base.update({
            "media_id": self.media_id,
            "capsule_id": self.capsule_id,
            "media_type": self.media_type
        })
        return base


@dataclass
class UserLoggedIn(DomainEvent):
    user_id: int
    openid: str
    
    def to_dict(self) -> Dict[str, Any]:
        base = super().to_dict()
        base.update({
            "user_id": self.user_id,
            "openid": self.openid
        })
        return base


@dataclass
class UserProfileUpdated(DomainEvent):
    user_id: int
    updated_fields: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        base = super().to_dict()
        base.update({
            "user_id": self.user_id,
            "updated_fields": self.updated_fields
        })
        return base


class AggregateRoot:
    _domain_events: List[DomainEvent] = field(default_factory=list, init=False)
    
    def __post_init__(self):
        if not hasattr(self, '_domain_events'):
            self._domain_events = []
    
    def register_event(self, event: DomainEvent) -> None:
        if not hasattr(self, '_domain_events'):
            self._domain_events = []
        self._domain_events.append(event)
    
    def pull_events(self) -> List[DomainEvent]:
        if not hasattr(self, '_domain_events'):
            self._domain_events = []
        events = self._domain_events.copy()
        self._domain_events.clear()
        return events
    
    def clear_events(self) -> None:
        if hasattr(self, '_domain_events'):
            self._domain_events.clear()
