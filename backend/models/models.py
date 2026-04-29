from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, Text, Boolean, DateTime, Float, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum
from .database import Base


class UserRole(str, enum.Enum):
    USER = "user"
    ADMIN = "admin"


class TriggerType(str, enum.Enum):
    DATE = "date"
    LOCATION = "location"
    WEATHER = "weather"
    STEPS = "steps"
    COMBINED = "combined"


class WeatherCondition(str, enum.Enum):
    SUNNY = "sunny"
    CLOUDY = "cloudy"
    RAINY = "rainy"
    SNOWY = "snowy"
    WINDY = "windy"
    FOGGY = "foggy"


class CapsuleStatus(str, enum.Enum):
    SEALED = "sealed"
    UNLOCKED = "unlocked"
    EXPIRED = "expired"


class MediaType(str, enum.Enum):
    TEXT = "text"
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"


class User(Base):
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    openid: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    session_key: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    unionid: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    
    nickname: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    
    role: Mapped[UserRole] = mapped_column(SQLEnum(UserRole), default=UserRole.USER)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    capsules: Mapped[List["Capsule"]] = relationship("Capsule", back_populates="owner", foreign_keys="Capsule.owner_id")
    received_capsules: Mapped[List["Capsule"]] = relationship("Capsule", back_populates="recipient", foreign_keys="Capsule.recipient_id")
    unlock_logs: Mapped[List["UnlockLog"]] = relationship("UnlockLog", back_populates="user")


class Capsule(Base):
    __tablename__ = "capsules"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    recipient_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    recipient_name: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    
    status: Mapped[CapsuleStatus] = mapped_column(SQLEnum(CapsuleStatus), default=CapsuleStatus.SEALED)
    unlock_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)
    allow_reply: Mapped[bool] = mapped_column(Boolean, default=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    owner: Mapped["User"] = relationship("User", back_populates="capsules", foreign_keys=[owner_id])
    recipient: Mapped[Optional["User"]] = relationship("User", back_populates="received_capsules", foreign_keys=[recipient_id])
    trigger_conditions: Mapped[List["TriggerCondition"]] = relationship("TriggerCondition", back_populates="capsule", cascade="all, delete-orphan")
    media: Mapped[List["Media"]] = relationship("Media", back_populates="capsule", cascade="all, delete-orphan")
    unlock_logs: Mapped[List["UnlockLog"]] = relationship("UnlockLog", back_populates="capsule")


class TriggerCondition(Base):
    __tablename__ = "trigger_conditions"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    capsule_id: Mapped[int] = mapped_column(ForeignKey("capsules.id"), nullable=False, index=True)
    
    trigger_type: Mapped[TriggerType] = mapped_column(SQLEnum(TriggerType), nullable=False)
    is_combined: Mapped[bool] = mapped_column(Boolean, default=False)
    combined_operator: Mapped[Optional[str]] = mapped_column(String(3), default="AND")
    
    target_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    location_lat: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    location_lng: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    location_radius: Mapped[Optional[float]] = mapped_column(Float, default=100.0)
    location_name: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    
    weather_condition: Mapped[Optional[WeatherCondition]] = mapped_column(SQLEnum(WeatherCondition), nullable=True)
    weather_time_start: Mapped[Optional[int]] = mapped_column(nullable=True)
    weather_time_end: Mapped[Optional[int]] = mapped_column(nullable=True)
    
    steps_threshold: Mapped[Optional[int]] = mapped_column(nullable=True)
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    triggered_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    capsule: Mapped["Capsule"] = relationship("Capsule", back_populates="trigger_conditions")


class Media(Base):
    __tablename__ = "media"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    capsule_id: Mapped[int] = mapped_column(ForeignKey("capsules.id"), nullable=False, index=True)
    
    media_type: Mapped[MediaType] = mapped_column(SQLEnum(MediaType), nullable=False)
    content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    file_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    file_name: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)
    file_size: Mapped[Optional[int]] = mapped_column(nullable=True)
    mime_type: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    
    duration: Mapped[Optional[int]] = mapped_column(nullable=True)
    thumbnail_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    
    sort_order: Mapped[int] = mapped_column(default=0)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    capsule: Mapped["Capsule"] = relationship("Capsule", back_populates="media")


class UnlockLog(Base):
    __tablename__ = "unlock_logs"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    capsule_id: Mapped[int] = mapped_column(ForeignKey("capsules.id"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    
    trigger_type: Mapped[str] = mapped_column(String(32), nullable=False)
    trigger_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    location_lat: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    location_lng: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    weather_at_unlock: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    steps_at_unlock: Mapped[Optional[int]] = mapped_column(nullable=True)
    
    unlocked_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    capsule: Mapped["Capsule"] = relationship("Capsule", back_populates="unlock_logs")
    user: Mapped["User"] = relationship("User", back_populates="unlock_logs")
