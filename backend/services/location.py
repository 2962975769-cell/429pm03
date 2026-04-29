from typing import Tuple
from geopy.distance import geodesic


class LocationService:
    
    @staticmethod
    def calculate_distance(
        lat1: float,
        lng1: float,
        lat2: float,
        lng2: float
    ) -> float:
        point1 = (lat1, lng1)
        point2 = (lat2, lng2)
        return geodesic(point1, point2).meters
    
    @staticmethod
    def is_within_radius(
        user_lat: float,
        user_lng: float,
        target_lat: float,
        target_lng: float,
        radius: float
    ) -> bool:
        distance = LocationService.calculate_distance(
            user_lat, user_lng, target_lat, target_lng
        )
        return distance <= radius
    
    @staticmethod
    def format_coordinates(lat: float, lng: float) -> str:
        lat_dir = "N" if lat >= 0 else "S"
        lng_dir = "E" if lng >= 0 else "W"
        return f"{abs(lat):.6f}°{lat_dir}, {abs(lng):.6f}°{lng_dir}"
