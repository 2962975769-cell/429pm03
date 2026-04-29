from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Dict, Any
import httpx
import logging

from domain import (
    Location, WeatherCondition,
    ITriggerSpecification, TriggerCheckContext, TriggerResult, TriggerType
)
from config import settings

logger = logging.getLogger(__name__)


@dataclass
class WeChatSession:
    openid: str
    session_key: str
    unionid: Optional[str] = None


class IWeChatService(ABC):
    
    @abstractmethod
    async def get_session(self, code: str) -> Optional[WeChatSession]:
        pass


class WeChatService(IWeChatService):
    
    def __init__(self, app_id: Optional[str] = None, app_secret: Optional[str] = None):
        self._app_id = app_id or settings.WECHAT_APP_ID
        self._app_secret = app_secret or settings.WECHAT_APP_SECRET
    
    async def get_session(self, code: str) -> Optional[WeChatSession]:
        if not self._app_id or not self._app_secret:
            logger.warning("微信 AppID 或 AppSecret 未配置")
            return None
        
        url = "https://api.weixin.qq.com/sns/jscode2session"
        params = {
            "appid": self._app_id,
            "secret": self._app_secret,
            "js_code": code,
            "grant_type": "authorization_code"
        }
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url, params=params, timeout=10.0)
                data = response.json()
                
                if "errcode" in data:
                    logger.error(f"微信登录失败: {data}")
                    return None
                
                return WeChatSession(
                    openid=data.get("openid"),
                    session_key=data.get("session_key"),
                    unionid=data.get("unionid")
                )
                
            except Exception as e:
                logger.error(f"微信 API 调用失败: {str(e)}", exc_info=True)
                return None


class IWeatherService(ABC):
    
    @abstractmethod
    async def get_current_weather(self, lat: float, lng: float) -> Optional[WeatherCondition]:
        pass
    
    @abstractmethod
    def map_weather_text(self, weather_text: str) -> WeatherCondition:
        pass


WEATHER_CONDITION_MAP: Dict[str, WeatherCondition] = {
    "晴": WeatherCondition.SUNNY,
    "Clear": WeatherCondition.SUNNY,
    "clear sky": WeatherCondition.SUNNY,
    
    "多云": WeatherCondition.CLOUDY,
    "阴": WeatherCondition.CLOUDY,
    "Clouds": WeatherCondition.CLOUDY,
    "few clouds": WeatherCondition.CLOUDY,
    "scattered clouds": WeatherCondition.CLOUDY,
    "broken clouds": WeatherCondition.CLOUDY,
    "overcast clouds": WeatherCondition.CLOUDY,
    
    "小雨": WeatherCondition.RAINY,
    "中雨": WeatherCondition.RAINY,
    "大雨": WeatherCondition.RAINY,
    "阵雨": WeatherCondition.RAINY,
    "雷阵雨": WeatherCondition.RAINY,
    "Rain": WeatherCondition.RAINY,
    "light rain": WeatherCondition.RAINY,
    "moderate rain": WeatherCondition.RAINY,
    "heavy intensity rain": WeatherCondition.RAINY,
    "very heavy rain": WeatherCondition.RAINY,
    "extreme rain": WeatherCondition.RAINY,
    "freezing rain": WeatherCondition.RAINY,
    "light intensity shower rain": WeatherCondition.RAINY,
    "shower rain": WeatherCondition.RAINY,
    "heavy intensity shower rain": WeatherCondition.RAINY,
    "ragged shower rain": WeatherCondition.RAINY,
    
    "小雪": WeatherCondition.SNOWY,
    "中雪": WeatherCondition.SNOWY,
    "大雪": WeatherCondition.SNOWY,
    "阵雪": WeatherCondition.SNOWY,
    "Snow": WeatherCondition.SNOWY,
    "light snow": WeatherCondition.SNOWY,
    "Snow": WeatherCondition.SNOWY,
    "heavy snow": WeatherCondition.SNOWY,
    "sleet": WeatherCondition.SNOWY,
    "light shower sleet": WeatherCondition.SNOWY,
    "shower sleet": WeatherCondition.SNOWY,
    "light rain and snow": WeatherCondition.SNOWY,
    "rain and snow": WeatherCondition.SNOWY,
    "light shower snow": WeatherCondition.SNOWY,
    "shower snow": WeatherCondition.SNOWY,
    "heavy shower snow": WeatherCondition.SNOWY,
    
    "风": WeatherCondition.WINDY,
    "大风": WeatherCondition.WINDY,
    "Squall": WeatherCondition.WINDY,
    "Tornado": WeatherCondition.WINDY,
    
    "雾": WeatherCondition.FOGGY,
    "霾": WeatherCondition.FOGGY,
    "Mist": WeatherCondition.FOGGY,
    "Smoke": WeatherCondition.FOGGY,
    "Haze": WeatherCondition.FOGGY,
    "sand/ dust whirls": WeatherCondition.FOGGY,
    "fog": WeatherCondition.FOGGY,
    "sand": WeatherCondition.FOGGY,
    "dust": WeatherCondition.FOGGY,
    "volcanic ash": WeatherCondition.FOGGY,
    "squalls": WeatherCondition.FOGGY,
}


class WeatherService(IWeatherService):
    
    def __init__(self, api_key: Optional[str] = None):
        self._api_key = api_key or settings.WEATHER_API_KEY
    
    def map_weather_text(self, weather_text: str) -> WeatherCondition:
        if not weather_text:
            return WeatherCondition.CLOUDY
        
        weather_lower = weather_text.lower()
        
        for key, value in WEATHER_CONDITION_MAP.items():
            if key.lower() in weather_lower:
                return value
        
        return WeatherCondition.CLOUDY
    
    async def get_current_weather(self, lat: float, lng: float) -> Optional[WeatherCondition]:
        if not self._api_key:
            logger.debug("天气 API Key 未配置，返回默认值")
            return None
        
        url = "https://api.openweathermap.org/data/2.5/weather"
        params = {
            "lat": lat,
            "lon": lng,
            "appid": self._api_key,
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
                    
                    condition = self.map_weather_text(weather_main)
                    if condition == WeatherCondition.CLOUDY and weather_desc:
                        condition = self.map_weather_text(weather_desc)
                    
                    logger.debug(f"获取天气成功: {weather_main} -> {condition.value}")
                    return condition
                else:
                    logger.warning(f"天气 API 调用失败，状态码: {response.status_code}")
                    return None
                    
            except Exception as e:
                logger.error(f"天气 API 调用失败: {str(e)}", exc_info=True)
                return None


class ILocationService(ABC):
    
    @abstractmethod
    def calculate_distance(
        self,
        lat1: float, lng1: float,
        lat2: float, lng2: float
    ) -> float:
        pass
    
    @abstractmethod
    def is_within_radius(
        self,
        user_lat: float, user_lng: float,
        target_lat: float, target_lng: float,
        radius_meters: float
    ) -> bool:
        pass


class LocationService(ILocationService):
    
    def calculate_distance(
        self,
        lat1: float, lng1: float,
        lat2: float, lng2: float
    ) -> float:
        try:
            from geopy.distance import geodesic
            point1 = (lat1, lng1)
            point2 = (lat2, lng2)
            return geodesic(point1, point2).meters
        except ImportError:
            import math
            R = 6371000
            
            lat1_rad = math.radians(lat1)
            lat2_rad = math.radians(lat2)
            delta_lat = math.radians(lat2 - lat1)
            delta_lng = math.radians(lng2 - lng1)
            
            a = (math.sin(delta_lat / 2) ** 2 +
                 math.cos(lat1_rad) * math.cos(lat2_rad) *
                 math.sin(delta_lng / 2) ** 2)
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
            
            return R * c
    
    def is_within_radius(
        self,
        user_lat: float, user_lng: float,
        target_lat: float, target_lng: float,
        radius_meters: float
    ) -> bool:
        distance = self.calculate_distance(
            user_lat, user_lng,
            target_lat, target_lng
        )
        return distance <= radius_meters


_location_service: Optional[ILocationService] = None
_weather_service: Optional[IWeatherService] = None
_wechat_service: Optional[IWeChatService] = None


def get_location_service() -> ILocationService:
    global _location_service
    if _location_service is None:
        _location_service = LocationService()
    return _location_service


def get_weather_service() -> IWeatherService:
    global _weather_service
    if _weather_service is None:
        _weather_service = WeatherService()
    return _weather_service


def get_wechat_service() -> IWeChatService:
    global _wechat_service
    if _wechat_service is None:
        _wechat_service = WeChatService()
    return _wechat_service


def set_services(
    location: Optional[ILocationService] = None,
    weather: Optional[IWeatherService] = None,
    wechat: Optional[IWeChatService] = None
) -> None:
    global _location_service, _weather_service, _wechat_service
    
    if location:
        _location_service = location
    if weather:
        _weather_service = weather
    if wechat:
        _wechat_service = wechat
