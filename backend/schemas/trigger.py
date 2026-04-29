from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from models.models import TriggerType, WeatherCondition


class TriggerConditionBase(BaseModel):
    trigger_type: TriggerType
    is_combined: bool = False
    combined_operator: Optional[str] = "AND"
    
    target_date: Optional[datetime] = None
    
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    location_radius: Optional[float] = 100.0
    location_name: Optional[str] = Field(None, max_length=128)
    
    weather_condition: Optional[WeatherCondition] = None
    weather_time_start: Optional[int] = None
    weather_time_end: Optional[int] = None
    
    steps_threshold: Optional[int] = None


class TriggerConditionCreate(TriggerConditionBase):
    capsule_id: int


class TriggerConditionResponse(TriggerConditionBase):
    id: int
    capsule_id: int
    is_active: bool
    triggered_at: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True
