from __future__ import annotations

from typing import Optional, Any
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
import logging

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src import (
    IUnitOfWork, IUnitOfWorkFactory,
    IEventBus, InMemoryEventBus,
    UserService, CapsuleService, TriggerService, MediaService,
    SQLAlchemyUnitOfWorkFactory,
    get_uow_factory, set_uow_factory,
    get_event_bus, set_event_bus,
    setup_event_handlers,
    get_wechat_service, get_weather_service, get_location_service
)

logger = logging.getLogger(__name__)


@dataclass
class DIContainer:
    event_bus: IEventBus = field(default_factory=InMemoryEventBus)
    session_maker: Optional[async_sessionmaker] = None
    uow_factory: Optional[IUnitOfWorkFactory] = None
    
    _user_service: Optional[UserService] = field(default=None, init=False)
    _capsule_service: Optional[CapsuleService] = field(default=None, init=False)
    _trigger_service: Optional[TriggerService] = field(default=None, init=False)
    _media_service: Optional[MediaService] = field(default=None, init=False)
    
    def __post_init__(self):
        set_event_bus(self.event_bus)
        
        if self.session_maker:
            self.uow_factory = SQLAlchemyUnitOfWorkFactory(
                session_maker=self.session_maker,
                event_bus=self.event_bus
            )
            set_uow_factory(self.uow_factory)
    
    @asynccontextmanager
    async def get_unit_of_work(self) -> Any:
        if not self.uow_factory:
            raise RuntimeError("UnitOfWorkFactory 未初始化")
        
        async with self.uow_factory.create() as uow:
            yield uow
    
    def get_user_service(self) -> UserService:
        if self._user_service is None:
            if not self.uow_factory:
                raise RuntimeError("UnitOfWorkFactory 未初始化")
            
            self._user_service = UserService(
                uow=None,
                event_bus=self.event_bus
            )
        return self._user_service
    
    def get_capsule_service(self) -> CapsuleService:
        if self._capsule_service is None:
            if not self.uow_factory:
                raise RuntimeError("UnitOfWorkFactory 未初始化")
            
            self._capsule_service = CapsuleService(
                uow=None,
                event_bus=self.event_bus
            )
        return self._capsule_service
    
    def get_trigger_service(self) -> TriggerService:
        if self._trigger_service is None:
            if not self.uow_factory:
                raise RuntimeError("UnitOfWorkFactory 未初始化")
            
            self._trigger_service = TriggerService(
                uow=None,
                event_bus=self.event_bus
            )
        return self._trigger_service
    
    def get_media_service(self) -> MediaService:
        if self._media_service is None:
            if not self.uow_factory:
                raise RuntimeError("UnitOfWorkFactory 未初始化")
            
            self._media_service = MediaService(
                uow=None,
                event_bus=self.event_bus
            )
        return self._media_service


_container: Optional[DIContainer] = None


def get_container() -> DIContainer:
    global _container
    if _container is None:
        raise RuntimeError("DI 容器未初始化")
    return _container


def init_container(
    session_maker: Optional[async_sessionmaker] = None,
    event_bus: Optional[IEventBus] = None
) -> DIContainer:
    global _container
    
    if event_bus is None:
        event_bus = InMemoryEventBus()
    
    _container = DIContainer(
        event_bus=event_bus,
        session_maker=session_maker
    )
    
    setup_event_handlers(event_bus)
    
    logger.info("DI 容器初始化完成")
    
    return _container


async def get_current_uow() -> IUnitOfWork:
    container = get_container()
    async with container.get_unit_of_work() as uow:
        yield uow


def create_user_service() -> UserService:
    container = get_container()
    return container.get_user_service()


def create_capsule_service() -> CapsuleService:
    container = get_container()
    return container.get_capsule_service()


def create_trigger_service() -> TriggerService:
    container = get_container()
    return container.get_trigger_service()


def create_media_service() -> MediaService:
    container = get_container()
    return container.get_media_service()
