from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Optional, List, Any, AsyncIterator
from dataclasses import dataclass, field
import logging

from sqlalchemy.ext.asyncio import AsyncSession

from domain import (
    IUserRepository, ICapsuleRepository, ITriggerConditionRepository, IMediaRepository,
    DomainEvent, AggregateRoot
)
from application import IUnitOfWork, IUnitOfWorkFactory, IEventBus, get_event_bus
from .repositories import (
    SQLAlchemyUserRepository,
    SQLAlchemyCapsuleRepository,
    SQLAlchemyTriggerConditionRepository,
    SQLAlchemyMediaRepository
)

logger = logging.getLogger(__name__)


@dataclass
class SQLAlchemyUnitOfWork(IUnitOfWork):
    _session: AsyncSession
    _event_bus: Optional[IEventBus] = None
    
    _users: Optional[IUserRepository] = field(default=None, init=False)
    _capsules: Optional[ICapsuleRepository] = field(default=None, init=False)
    _trigger_conditions: Optional[ITriggerConditionRepository] = field(default=None, init=False)
    _media: Optional[IMediaRepository] = field(default=None, init=False)
    
    _pending_events: List[DomainEvent] = field(default_factory=list, init=False)
    _tracked_aggregates: List[AggregateRoot] = field(default_factory=list, init=False)
    
    def __post_init__(self):
        if self._event_bus is None:
            self._event_bus = get_event_bus()
    
    @property
    def users(self) -> IUserRepository:
        if self._users is None:
            self._users = SQLAlchemyUserRepository(self._session)
        return self._users
    
    @property
    def capsules(self) -> ICapsuleRepository:
        if self._capsules is None:
            self._capsules = SQLAlchemyCapsuleRepository(self._session)
        return self._capsules
    
    @property
    def trigger_conditions(self) -> ITriggerConditionRepository:
        if self._trigger_conditions is None:
            self._trigger_conditions = SQLAlchemyTriggerConditionRepository(self._session)
        return self._trigger_conditions
    
    @property
    def media(self) -> IMediaRepository:
        if self._media is None:
            self._media = SQLAlchemyMediaRepository(self._session)
        return self._media
    
    def track_aggregate(self, aggregate: AggregateRoot) -> None:
        self._tracked_aggregates.append(aggregate)
    
    def register_event(self, event: DomainEvent) -> None:
        self._pending_events.append(event)
        logger.debug(f"注册领域事件: {type(event).__name__}, event_id: {event.event_id}")
    
    def get_events(self) -> List[DomainEvent]:
        return self._pending_events.copy()
    
    def clear_events(self) -> None:
        self._pending_events.clear()
    
    def _collect_aggregate_events(self) -> None:
        for aggregate in self._tracked_aggregates:
            events = aggregate.pull_events()
            self._pending_events.extend(events)
            logger.debug(f"从聚合根收集事件: {type(aggregate).__name__}, 事件数: {len(events)}")
    
    async def commit(self) -> None:
        try:
            self._collect_aggregate_events()
            
            await self._session.commit()
            
            if self._pending_events:
                logger.info(f"准备发布 {len(self._pending_events)} 个领域事件")
                
                for event in self._pending_events:
                    await self._event_bus.publish(event)
                
                self.clear_events()
            
            self._tracked_aggregates.clear()
            
        except Exception as e:
            logger.error(f"事务提交失败: {str(e)}", exc_info=True)
            await self.rollback()
            raise
    
    async def rollback(self) -> None:
        try:
            await self._session.rollback()
            logger.info("事务已回滚")
        except Exception as e:
            logger.error(f"事务回滚失败: {str(e)}", exc_info=True)
        finally:
            self.clear_events()
            self._tracked_aggregates.clear()


class SQLAlchemyUnitOfWorkFactory(IUnitOfWorkFactory):
    
    def __init__(self, session_maker: Any, event_bus: Optional[IEventBus] = None):
        self._session_maker = session_maker
        self._event_bus = event_bus
    
    @asynccontextmanager
    async def create(self) -> AsyncIterator[IUnitOfWork]:
        session: AsyncSession = self._session_maker()
        uow = None
        
        try:
            uow = SQLAlchemyUnitOfWork(
                session=session,
                event_bus=self._event_bus
            )
            
            yield uow
            
        except Exception as e:
            logger.error(f"工作单元创建失败: {str(e)}", exc_info=True)
            if uow:
                await uow.rollback()
            raise
        finally:
            await session.close()


_uow_factory: Optional[IUnitOfWorkFactory] = None


def set_uow_factory(factory: IUnitOfWorkFactory) -> None:
    global _uow_factory
    _uow_factory = factory


def get_uow_factory() -> IUnitOfWorkFactory:
    global _uow_factory
    if _uow_factory is None:
        raise RuntimeError("UnitOfWorkFactory 未初始化")
    return _uow_factory


@asynccontextmanager
async def get_unit_of_work() -> AsyncIterator[IUnitOfWork]:
    factory = get_uow_factory()
    async with factory.create() as uow:
        yield uow
