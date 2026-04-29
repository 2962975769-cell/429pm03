from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models.models import (
    Capsule, TriggerCondition, UnlockLog, User,
    TriggerType, CapsuleStatus, WeatherCondition
)
from .location import LocationService
from .weather import WeatherService


class TriggerCheckResult:
    def __init__(self, triggered: bool, trigger_type: Optional[str] = None, details: Optional[Dict] = None):
        self.triggered = triggered
        self.trigger_type = trigger_type
        self.details = details or {}


class TriggerService:
    
    @staticmethod
    async def check_date_condition(
        condition: TriggerCondition,
        current_time: Optional[datetime] = None
    ) -> TriggerCheckResult:
        if not condition.target_date:
            return TriggerCheckResult(triggered=False)
        
        current_time = current_time or datetime.utcnow()
        
        if current_time >= condition.target_date:
            return TriggerCheckResult(
                triggered=True,
                trigger_type=TriggerType.DATE.value,
                details={
                    "target_date": condition.target_date.isoformat(),
                    "unlocked_at": current_time.isoformat()
                }
            )
        
        return TriggerCheckResult(triggered=False)
    
    @staticmethod
    async def check_location_condition(
        condition: TriggerCondition,
        user_lat: float,
        user_lng: float
    ) -> TriggerCheckResult:
        if condition.location_lat is None or condition.location_lng is None:
            return TriggerCheckResult(triggered=False)
        
        radius = condition.location_radius or 100.0
        
        is_within = LocationService.is_within_radius(
            user_lat, user_lng,
            condition.location_lat, condition.location_lng,
            radius
        )
        
        if is_within:
            distance = LocationService.calculate_distance(
                user_lat, user_lng,
                condition.location_lat, condition.location_lng
            )
            return TriggerCheckResult(
                triggered=True,
                trigger_type=TriggerType.LOCATION.value,
                details={
                    "location_name": condition.location_name,
                    "target_lat": condition.location_lat,
                    "target_lng": condition.location_lng,
                    "user_lat": user_lat,
                    "user_lng": user_lng,
                    "distance": distance,
                    "radius": radius
                }
            )
        
        return TriggerCheckResult(triggered=False)
    
    @staticmethod
    async def check_weather_condition(
        condition: TriggerCondition,
        user_lat: float,
        user_lng: float
    ) -> TriggerCheckResult:
        if not condition.weather_condition:
            return TriggerCheckResult(triggered=False)
        
        weather_match = await WeatherService.check_weather_condition(
            condition.weather_condition,
            user_lat,
            user_lng,
            condition.weather_time_start,
            condition.weather_time_end
        )
        
        if weather_match:
            return TriggerCheckResult(
                triggered=True,
                trigger_type=TriggerType.WEATHER.value,
                details={
                    "weather_condition": condition.weather_condition.value,
                    "time_start": condition.weather_time_start,
                    "time_end": condition.weather_time_end
                }
            )
        
        return TriggerCheckResult(triggered=False)
    
    @staticmethod
    async def check_steps_condition(
        condition: TriggerCondition,
        current_steps: int
    ) -> TriggerCheckResult:
        if condition.steps_threshold is None:
            return TriggerCheckResult(triggered=False)
        
        if current_steps >= condition.steps_threshold:
            return TriggerCheckResult(
                triggered=True,
                trigger_type=TriggerType.STEPS.value,
                details={
                    "steps_threshold": condition.steps_threshold,
                    "current_steps": current_steps
                }
            )
        
        return TriggerCheckResult(triggered=False)
    
    @staticmethod
    async def check_single_condition(
        condition: TriggerCondition,
        user_lat: Optional[float] = None,
        user_lng: Optional[float] = None,
        current_steps: Optional[int] = None,
        current_time: Optional[datetime] = None
    ) -> TriggerCheckResult:
        if condition.trigger_type == TriggerType.DATE:
            return await TriggerService.check_date_condition(condition, current_time)
        
        elif condition.trigger_type == TriggerType.LOCATION:
            if user_lat is None or user_lng is None:
                return TriggerCheckResult(triggered=False)
            return await TriggerService.check_location_condition(condition, user_lat, user_lng)
        
        elif condition.trigger_type == TriggerType.WEATHER:
            if user_lat is None or user_lng is None:
                return TriggerCheckResult(triggered=False)
            return await TriggerService.check_weather_condition(condition, user_lat, user_lng)
        
        elif condition.trigger_type == TriggerType.STEPS:
            if current_steps is None:
                return TriggerCheckResult(triggered=False)
            return await TriggerService.check_steps_condition(condition, current_steps)
        
        return TriggerCheckResult(triggered=False)
    
    @staticmethod
    async def check_all_conditions(
        conditions: List[TriggerCondition],
        user_lat: Optional[float] = None,
        user_lng: Optional[float] = None,
        current_steps: Optional[int] = None,
        current_time: Optional[datetime] = None
    ) -> List[TriggerCheckResult]:
        results = []
        for condition in conditions:
            if not condition.is_active or condition.triggered_at is not None:
                continue
            
            if condition.is_combined and condition.combined_operator:
                pass
            
            result = await TriggerService.check_single_condition(
                condition,
                user_lat,
                user_lng,
                current_steps,
                current_time
            )
            results.append(result)
        
        return results
    
    @staticmethod
    async def try_unlock_capsule(
        db: AsyncSession,
        capsule: Capsule,
        user: User,
        trigger_result: TriggerCheckResult,
        user_lat: Optional[float] = None,
        user_lng: Optional[float] = None,
        current_weather: Optional[str] = None,
        current_steps: Optional[int] = None
    ) -> bool:
        if capsule.status != CapsuleStatus.SEALED:
            return False
        
        capsule.status = CapsuleStatus.UNLOCKED
        capsule.unlock_at = datetime.utcnow()
        
        unlock_log = UnlockLog(
            capsule_id=capsule.id,
            user_id=user.id,
            trigger_type=trigger_result.trigger_type or "unknown",
            trigger_details=str(trigger_result.details) if trigger_result.details else None,
            location_lat=user_lat,
            location_lng=user_lng,
            weather_at_unlock=current_weather,
            steps_at_unlock=current_steps
        )
        
        db.add(unlock_log)
        
        for condition in capsule.trigger_conditions:
            if condition.is_active and not condition.triggered_at:
                condition.triggered_at = datetime.utcnow()
                condition.is_active = False
        
        await db.commit()
        
        return True
