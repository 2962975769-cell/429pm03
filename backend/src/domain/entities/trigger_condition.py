from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any, List
from typing import TYPE_CHECKING

from .value_objects import (
    TriggerConfig, TriggerCheckContext, TriggerResult,
    TriggerType, Location, LocationRadius, TimeRange, StepsThreshold, WeatherCondition
)
from .specifications import ITriggerSpecification
from .events import AggregateRoot

if TYPE_CHECKING:
    from .capsule import Capsule


class ITriggerStrategy(ABC):
    
    @abstractmethod
    def get_type(self) -> TriggerType:
        pass
    
    @abstractmethod
    def check(self, context: TriggerCheckContext, config: TriggerConfig) -> TriggerResult:
        pass
    
    @abstractmethod
    def validate_config(self, config: TriggerConfig) -> bool:
        pass


class DateTriggerStrategy(ITriggerStrategy):
    
    def get_type(self) -> TriggerType:
        return TriggerType.DATE
    
    def validate_config(self, config: TriggerConfig) -> bool:
        return config.target_date is not None
    
    def check(self, context: TriggerCheckContext, config: TriggerConfig) -> TriggerResult:
        if not config.target_date:
            return TriggerResult.not_satisfied()
        
        if context.current_time >= config.target_date:
            return TriggerResult.satisfied(
                trigger_type=TriggerType.DATE,
                details={
                    "target_date": config.target_date.isoformat(),
                    "checked_at": context.current_time.isoformat()
                }
            )
        
        return TriggerResult.not_satisfied()


class LocationTriggerStrategy(ITriggerStrategy):
    
    def __init__(self, location_service: Any = None):
        self._location_service = location_service
    
    def get_type(self) -> TriggerType:
        return TriggerType.LOCATION
    
    def validate_config(self, config: TriggerConfig) -> bool:
        return config.location is not None
    
    def check(self, context: TriggerCheckContext, config: TriggerConfig) -> TriggerResult:
        if config.location is None:
            return TriggerResult.not_satisfied()
        
        if context.user_location is None:
            return TriggerResult.not_satisfied()
        
        radius = config.location_radius.radius_meters if config.location_radius else 100.0
        
        distance = self._calculate_distance(
            context.user_location.lat, context.user_location.lng,
            config.location.lat, config.location.lng
        )
        
        if distance <= radius:
            return TriggerResult.satisfied(
                trigger_type=TriggerType.LOCATION,
                details={
                    "location_name": config.location.name,
                    "target_lat": config.location.lat,
                    "target_lng": config.location.lng,
                    "user_lat": context.user_location.lat,
                    "user_lng": context.user_location.lng,
                    "distance_meters": distance,
                    "radius_meters": radius
                }
            )
        
        return TriggerResult.not_satisfied()
    
    def _calculate_distance(
        self,
        lat1: float, lng1: float,
        lat2: float, lng2: float
    ) -> float:
        from geopy.distance import geodesic
        
        point1 = (lat1, lng1)
        point2 = (lat2, lng2)
        return geodesic(point1, point2).meters


class WeatherTriggerStrategy(ITriggerStrategy):
    
    def __init__(self, weather_service: Any = None):
        self._weather_service = weather_service
    
    def get_type(self) -> TriggerType:
        return TriggerType.WEATHER
    
    def validate_config(self, config: TriggerConfig) -> bool:
        return config.weather_condition is not None
    
    def check(self, context: TriggerCheckContext, config: TriggerConfig) -> TriggerResult:
        if config.weather_condition is None:
            return TriggerResult.not_satisfied()
        
        if config.time_range is not None:
            hour = context.current_hour or context.current_time.hour
            if not config.time_range.is_time_in_range(hour):
                return TriggerResult.not_satisfied()
        
        if context.current_weather is not None:
            if context.current_weather == config.weather_condition:
                return TriggerResult.satisfied(
                    trigger_type=TriggerType.WEATHER,
                    details={
                        "weather_condition": config.weather_condition.value,
                        "current_weather": context.current_weather.value,
                        "time_range": config.time_range.to_dict() if config.time_range else None
                    }
                )
        
        return TriggerResult.not_satisfied()


class StepsTriggerStrategy(ITriggerStrategy):
    
    def get_type(self) -> TriggerType:
        return TriggerType.STEPS
    
    def validate_config(self, config: TriggerConfig) -> bool:
        return config.steps_threshold is not None
    
    def check(self, context: TriggerCheckContext, config: TriggerConfig) -> TriggerResult:
        if config.steps_threshold is None:
            return TriggerResult.not_satisfied()
        
        if context.current_steps is None:
            return TriggerResult.not_satisfied()
        
        if context.current_steps >= config.steps_threshold.steps:
            return TriggerResult.satisfied(
                trigger_type=TriggerType.STEPS,
                details={
                    "steps_threshold": config.steps_threshold.steps,
                    "current_steps": context.current_steps
                }
            )
        
        return TriggerResult.not_satisfied()


class CombinedTriggerStrategy(ITriggerStrategy):
    
    def __init__(self, strategy_registry: Dict[TriggerType, ITriggerStrategy]):
        self._strategy_registry = strategy_registry
    
    def get_type(self) -> TriggerType:
        return TriggerType.COMBINED
    
    def validate_config(self, config: TriggerConfig) -> bool:
        return True
    
    def check(self, context: TriggerCheckContext, config: TriggerConfig) -> TriggerResult:
        return TriggerResult.not_satisfied()


class TriggerStrategyRegistry:
    _strategies: Dict[TriggerType, ITriggerStrategy] = {}
    
    @classmethod
    def register(cls, trigger_type: TriggerType, strategy: ITriggerStrategy) -> None:
        cls._strategies[trigger_type] = strategy
    
    @classmethod
    def get(cls, trigger_type: TriggerType) -> ITriggerStrategy:
        if trigger_type not in cls._strategies:
            raise ValueError(f"未注册的触发类型策略: {trigger_type}")
        return cls._strategies[trigger_type]
    
    @classmethod
    def initialize(cls) -> None:
        cls.register(TriggerType.DATE, DateTriggerStrategy())
        cls.register(TriggerType.LOCATION, LocationTriggerStrategy())
        cls.register(TriggerType.WEATHER, WeatherTriggerStrategy())
        cls.register(TriggerType.STEPS, StepsTriggerStrategy())


TriggerStrategyRegistry.initialize()


@dataclass
class TriggerCondition(AggregateRoot, ITriggerSpecification):
    id: Optional[int] = None
    capsule_id: Optional[int] = None
    
    config: TriggerConfig = field(default_factory=lambda: TriggerConfig(trigger_type=TriggerType.DATE))
    
    is_active: bool = True
    triggered_at: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    _strategy: Optional[ITriggerStrategy] = field(default=None, init=False)
    _capsule: Optional['Capsule'] = field(default=None, init=False)
    
    def __post_init__(self):
        super().__post_init__()
        self._strategy = TriggerStrategyRegistry.get(self.config.trigger_type)
    
    @property
    def strategy(self) -> ITriggerStrategy:
        if self._strategy is None or self._strategy.get_type() != self.config.trigger_type:
            self._strategy = TriggerStrategyRegistry.get(self.config.trigger_type)
        return self._strategy
    
    def get_trigger_type(self) -> TriggerType:
        return self.config.trigger_type
    
    def validate(self) -> bool:
        return self.strategy.validate_config(self.config)
    
    def check_with_details(self, context: TriggerCheckContext) -> TriggerResult:
        if not self.is_active:
            return TriggerResult.not_satisfied()
        
        if self.triggered_at is not None:
            return TriggerResult.not_satisfied()
        
        return self.strategy.check(context, self.config)
    
    def mark_triggered(self, triggered_at: Optional[datetime] = None) -> None:
        self.triggered_at = triggered_at or datetime.utcnow()
        self.is_active = False
    
    def set_capsule(self, capsule: 'Capsule') -> None:
        self._capsule = capsule
        if self.capsule_id is None:
            self.capsule_id = capsule.id
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "capsule_id": self.capsule_id,
            "config": self.config.to_dict(),
            "is_active": self.is_active,
            "triggered_at": self.triggered_at.isoformat() if self.triggered_at else None,
            "created_at": self.created_at.isoformat()
        }
    
    @classmethod
    def create(
        cls,
        trigger_type: TriggerType,
        capsule_id: int,
        target_date: Optional[datetime] = None,
        location: Optional[Location] = None,
        location_radius: Optional[LocationRadius] = None,
        weather_condition: Optional[WeatherCondition] = None,
        time_range: Optional[TimeRange] = None,
        steps_threshold: Optional[StepsThreshold] = None,
        combined_operator: str = "AND"
    ) -> 'TriggerCondition':
        config = TriggerConfig(
            trigger_type=trigger_type,
            target_date=target_date,
            location=location,
            location_radius=location_radius,
            weather_condition=weather_condition,
            time_range=time_range,
            steps_threshold=steps_threshold,
            combined_operator=combined_operator
        )
        
        trigger = cls(
            capsule_id=capsule_id,
            config=config
        )
        
        if not trigger.validate():
            raise ValueError(f"触发条件配置无效: {trigger_type.value}")
        
        from .events import TriggerConditionCreated
        trigger.register_event(TriggerConditionCreated(
            trigger_id=0,
            capsule_id=capsule_id,
            trigger_type=trigger_type.value
        ))
        
        return trigger
    
    @classmethod
    def from_orm_model(cls, orm_model: Any) -> 'TriggerCondition':
        from models.models import TriggerCondition as ORMTriggerCondition
        
        if not isinstance(orm_model, ORMTriggerCondition):
            raise TypeError(f"期望 ORMTriggerCondition，获得 {type(orm_model)}")
        
        location = None
        if orm_model.location_lat is not None and orm_model.location_lng is not None:
            location = Location(
                lat=orm_model.location_lat,
                lng=orm_model.location_lng,
                name=orm_model.location_name
            )
        
        location_radius = None
        if orm_model.location_radius is not None:
            location_radius = LocationRadius(radius_meters=orm_model.location_radius)
        
        time_range = None
        if orm_model.weather_time_start is not None or orm_model.weather_time_end is not None:
            time_range = TimeRange(
                start_hour=orm_model.weather_time_start,
                end_hour=orm_model.weather_time_end
            )
        
        steps_threshold = None
        if orm_model.steps_threshold is not None:
            steps_threshold = StepsThreshold(steps=orm_model.steps_threshold)
        
        config = TriggerConfig(
            trigger_type=orm_model.trigger_type,
            target_date=orm_model.target_date,
            location=location,
            location_radius=location_radius,
            weather_condition=orm_model.weather_condition,
            time_range=time_range,
            steps_threshold=steps_threshold,
            combined_operator=orm_model.combined_operator
        )
        
        return cls(
            id=orm_model.id,
            capsule_id=orm_model.capsule_id,
            config=config,
            is_active=orm_model.is_active,
            triggered_at=orm_model.triggered_at,
            created_at=orm_model.created_at
        )
