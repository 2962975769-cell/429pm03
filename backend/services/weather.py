from typing import Optional, Dict, Any
import httpx
from datetime import datetime
from config import settings
from models.models import WeatherCondition


WEATHER_CONDITION_MAP: Dict[str, WeatherCondition] = {
    "晴": WeatherCondition.SUNNY,
    "多云": WeatherCondition.CLOUDY,
    "阴": WeatherCondition.CLOUDY,
    "小雨": WeatherCondition.RAINY,
    "中雨": WeatherCondition.RAINY,
    "大雨": WeatherCondition.RAINY,
    "阵雨": WeatherCondition.RAINY,
    "雷阵雨": WeatherCondition.RAINY,
    "小雪": WeatherCondition.SNOWY,
    "中雪": WeatherCondition.SNOWY,
    "大雪": WeatherCondition.SNOWY,
    "阵雪": WeatherCondition.SNOWY,
    "风": WeatherCondition.WINDY,
    "大风": WeatherCondition.WINDY,
    "雾": WeatherCondition.FOGGY,
    "霾": WeatherCondition.FOGGY,
}


class WeatherService:
    
    @staticmethod
    def map_weather_text(weather_text: str) -> WeatherCondition:
        for key, value in WEATHER_CONDITION_MAP.items():
            if key in weather_text:
                return value
        return WeatherCondition.CLOUDY
    
    @staticmethod
    def is_time_in_range(hour: int, start_hour: Optional[int], end_hour: Optional[int]) -> bool:
        if start_hour is None or end_hour is None:
            return True
        if start_hour <= end_hour:
            return start_hour <= hour <= end_hour
        else:
            return hour >= start_hour or hour <= end_hour
    
    @staticmethod
    async def get_current_weather(
        lat: float,
        lng: float
    ) -> Optional[Dict[str, Any]]:
        if not settings.WEATHER_API_KEY:
            return None
        
        url = "https://api.openweathermap.org/data/2.5/weather"
        params = {
            "lat": lat,
            "lon": lng,
            "appid": settings.WEATHER_API_KEY,
            "units": "metric",
            "lang": "zh_cn"
        }
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url, params=params, timeout=10.0)
                if response.status_code == 200:
                    data = response.json()
                    weather_main = data.get("weather", [{}])[0].get("main", "")
                    weather_desc = data.get("weather", [{}])[0].get("description", "")
                    return {
                        "condition": weather_main,
                        "description": weather_desc,
                        "temp": data.get("main", {}).get("temp"),
                        "humidity": data.get("main", {}).get("humidity"),
                        "wind_speed": data.get("wind", {}).get("speed"),
                        "raw": data
                    }
            except Exception:
                pass
        return None
    
    @staticmethod
    async def check_weather_condition(
        target_condition: WeatherCondition,
        lat: float,
        lng: float,
        time_start: Optional[int] = None,
        time_end: Optional[int] = None
    ) -> bool:
        current_hour = datetime.now().hour
        
        if not WeatherService.is_time_in_range(current_hour, time_start, time_end):
            return False
        
        current_weather = await WeatherService.get_current_weather(lat, lng)
        
        if not current_weather:
            if target_condition == WeatherCondition.SUNNY:
                return True
            return False
        
        condition_enum = WeatherService.map_weather_text(current_weather["condition"])
        
        return condition_enum == target_condition
