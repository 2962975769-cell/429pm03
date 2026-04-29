from __future__ import annotations

from datetime import datetime
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List, TypeVar, Generic
from enum import Enum


class TriggerType(Enum):
    DATE = "date"
    LOCATION = "location"
    WEATHER = "weather"
    STEPS = "steps"
    COMBINED = "combined"


class WeatherCondition(Enum):
    SUNNY = "sunny"
    CLOUDY = "cloudy"
    RAINY = "rainy"
    SNOWY = "snowy"
    WINDY = "windy"
    FOGGY = "foggy"


class CapsuleStatus(Enum):
    SEALED = "sealed"
    UNLOCKED = "unlocked"
    EXPIRED = "expired"


class MediaType(Enum):
    TEXT = "text"
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"


class UserRole(Enum):
    USER = "user"
    ADMIN = "admin"


T = TypeVar('T')


@dataclass(frozen=True)
class ValueObject(ABC):
    pass


@dataclass(frozen=True)
class Location(ValueObject):
    lat: float
    lng: float
    name: Optional[str] = None
    
    def __post_init__(self):
        if not (-90 <= self.lat <= 90):
            raise ValueError(f"纬度 {self.lat} 超出有效范围 [-90, 90]")
        if not (-180 <= self.lng <= 180):
            raise ValueError(f"经度 {self.lng} 超出有效范围 [-180, 180]")
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "lat": self.lat,
            "lng": self.lng,
            "name": self.name
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Location':
        return cls(
            lat=data["lat"],
            lng=data["lng"],
            name=data.get("name")
        )


@dataclass(frozen=True)
class LocationRadius(ValueObject):
    radius_meters: float = 100.0
    
    def __post_init__(self):
        if self.radius_meters <= 0:
            raise ValueError("半径必须大于0")
    
    def to_dict(self) -> Dict[str, Any]:
        return {"radius_meters": self.radius_meters}


@dataclass(frozen=True)
class TimeRange(ValueObject):
    start_hour: Optional[int] = None
    end_hour: Optional[int] = None
    
    def __post_init__(self):
        if self.start_hour is not None and not (0 <= self.start_hour <= 23):
            raise ValueError(f"开始小时 {self.start_hour} 超出有效范围 [0, 23]")
        if self.end_hour is not None and not (0 <= self.end_hour <= 23):
            raise ValueError(f"结束小时 {self.end_hour} 超出有效范围 [0, 23]")
    
    def is_time_in_range(self, hour: int) -> bool:
        if self.start_hour is None or self.end_hour is None:
            return True
        
        if self.start_hour <= self.end_hour:
            return self.start_hour <= hour <= self.end_hour
        else:
            return hour >= self.start_hour or hour <= self.end_hour
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "start_hour": self.start_hour,
            "end_hour": self.end_hour
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TimeRange':
        return cls(
            start_hour=data.get("start_hour"),
            end_hour=data.get("end_hour")
        )


@dataclass(frozen=True)
class StepsThreshold(ValueObject):
    steps: int
    
    def __post_init__(self):
        if self.steps <= 0:
            raise ValueError("步数阈值必须大于0")
    
    def to_dict(self) -> Dict[str, Any]:
        return {"steps": self.steps}


@dataclass(frozen=True)
class TriggerConfig(ValueObject):
    trigger_type: TriggerType
    
    target_date: Optional[datetime] = None
    location: Optional[Location] = None
    location_radius: Optional[LocationRadius] = None
    weather_condition: Optional[WeatherCondition] = None
    time_range: Optional[TimeRange] = None
    steps_threshold: Optional[StepsThreshold] = None
    
    combined_operator: Optional[str] = "AND"
    
    def to_dict(self) -> Dict[str, Any]:
        result = {
            "trigger_type": self.trigger_type.value,
            "combined_operator": self.combined_operator
        }
        
        if self.target_date:
            result["target_date"] = self.target_date.isoformat()
        if self.location:
            result["location"] = self.location.to_dict()
        if self.location_radius:
            result["location_radius"] = self.location_radius.to_dict()
        if self.weather_condition:
            result["weather_condition"] = self.weather_condition.value
        if self.time_range:
            result["time_range"] = self.time_range.to_dict()
        if self.steps_threshold:
            result["steps_threshold"] = self.steps_threshold.to_dict()
        
        return result
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TriggerConfig':
        target_date = None
        if data.get("target_date"):
            if isinstance(data["target_date"], str):
                target_date = datetime.fromisoformat(data["target_date"].replace("Z", "+00:00"))
            else:
                target_date = data["target_date"]
        
        location = None
        if data.get("location"):
            location = Location.from_dict(data["location"])
        
        location_radius = None
        if data.get("location_radius"):
            location_radius = LocationRadius(radius_meters=data["location_radius"]["radius_meters"])
        elif data.get("location_radius_meters"):
            location_radius = LocationRadius(radius_meters=data["location_radius_meters"])
        
        weather_condition = None
        if data.get("weather_condition"):
            if isinstance(data["weather_condition"], str):
                weather_condition = WeatherCondition(data["weather_condition"])
            else:
                weather_condition = data["weather_condition"]
        
        time_range = None
        if data.get("time_range"):
            time_range = TimeRange.from_dict(data["time_range"])
        elif data.get("weather_time_start") is not None or data.get("weather_time_end") is not None:
            time_range = TimeRange(
                start_hour=data.get("weather_time_start"),
                end_hour=data.get("weather_time_end")
            )
        
        steps_threshold = None
        if data.get("steps_threshold"):
            if isinstance(data["steps_threshold"], dict):
                steps_threshold = StepsThreshold(steps=data["steps_threshold"]["steps"])
            else:
                steps_threshold = StepsThreshold(steps=int(data["steps_threshold"]))
        
        trigger_type = TriggerType.DATE
        if data.get("trigger_type"):
            if isinstance(data["trigger_type"], str):
                trigger_type = TriggerType(data["trigger_type"])
            else:
                trigger_type = data["trigger_type"]
        
        return cls(
            trigger_type=trigger_type,
            target_date=target_date,
            location=location,
            location_radius=location_radius,
            weather_condition=weather_condition,
            time_range=time_range,
            steps_threshold=steps_threshold,
            combined_operator=data.get("combined_operator", "AND")
        )


@dataclass(frozen=True)
class TriggerCheckContext(ValueObject):
    current_time: datetime
    user_location: Optional[Location] = None
    current_weather: Optional[WeatherCondition] = None
    current_steps: Optional[int] = None
    current_hour: Optional[int] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "current_time": self.current_time.isoformat(),
            "user_location": self.user_location.to_dict() if self.user_location else None,
            "current_weather": self.current_weather.value if self.current_weather else None,
            "current_steps": self.current_steps,
            "current_hour": self.current_hour
        }
    
    @classmethod
    def create(
        cls,
        user_location: Optional[Location] = None,
        current_weather: Optional[WeatherCondition] = None,
        current_steps: Optional[int] = None
    ) -> 'TriggerCheckContext':
        now = datetime.utcnow()
        return cls(
            current_time=now,
            user_location=user_location,
            current_weather=current_weather,
            current_steps=current_steps,
            current_hour=now.hour
        )


@dataclass(frozen=True)
class TriggerResult(ValueObject):
    is_satisfied: bool
    trigger_type: Optional[TriggerType] = None
    details: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_satisfied": self.is_satisfied,
            "trigger_type": self.trigger_type.value if self.trigger_type else None,
            "details": self.details
        }
    
    @classmethod
    def satisfied(cls, trigger_type: TriggerType, details: Optional[Dict[str, Any]] = None) -> 'TriggerResult':
        return cls(
            is_satisfied=True,
            trigger_type=trigger_type,
            details=details or {}
        )
    
    @classmethod
    def not_satisfied(cls) -> 'TriggerResult':
        return cls(is_satisfied=False)
