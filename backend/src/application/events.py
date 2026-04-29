from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Callable, Type, TypeVar, List, Any, Dict
from dataclasses import dataclass, field
import asyncio
import logging

from domain.events import DomainEvent

T = TypeVar('T', bound=DomainEvent)
EventHandler = Callable[[T], Any]


logger = logging.getLogger(__name__)


class IEventBus(ABC):
    
    @abstractmethod
    def subscribe(self, event_type: Type[T], handler: EventHandler[T]) -> None:
        pass
    
    @abstractmethod
    async def publish(self, event: DomainEvent) -> None:
        pass
    
    @abstractmethod
    async def publish_all(self, events: List[DomainEvent]) -> None:
        pass


class IEventDispatcher(ABC):
    
    @abstractmethod
    def register(self, event_type: Type[T], handler: EventHandler[T]) -> None:
        pass
    
    @abstractmethod
    async def dispatch(self, event: DomainEvent) -> None:
        pass


@dataclass
class InMemoryEventBus(IEventBus):
    _handlers: Dict[Type[DomainEvent], List[EventHandler]] = field(default_factory=dict)
    
    def subscribe(self, event_type: Type[T], handler: EventHandler[T]) -> None:
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)
        logger.debug(f"已订阅事件: {event_type.__name__}")
    
    async def publish(self, event: DomainEvent) -> None:
        event_type = type(event)
        handlers = self._handlers.get(event_type, [])
        
        if not handlers:
            logger.debug(f"没有找到事件 {event_type.__name__} 的处理器")
            return
        
        logger.info(f"发布事件: {event_type.__name__}, event_id: {event.event_id}")
        
        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(event)
                else:
                    handler(event)
            except Exception as e:
                logger.error(
                    f"事件处理器执行失败: {event_type.__name__}, handler: {handler.__name__}, error: {str(e)}",
                    exc_info=True
                )
    
    async def publish_all(self, events: List[DomainEvent]) -> None:
        for event in events:
            await self.publish(event)


class EventDispatcher(IEventDispatcher):
    
    def __init__(self, event_bus: Optional[IEventBus] = None):
        self._event_bus = event_bus or InMemoryEventBus()
        self._local_handlers: Dict[Type[DomainEvent], List[EventHandler]] = {}
    
    def register(self, event_type: Type[T], handler: EventHandler[T]) -> None:
        if event_type not in self._local_handlers:
            self._local_handlers[event_type] = []
        self._local_handlers[event_type].append(handler)
    
    async def dispatch(self, event: DomainEvent) -> None:
        event_type = type(event)
        
        handlers = self._local_handlers.get(event_type, [])
        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(event)
                else:
                    handler(event)
            except Exception as e:
                logger.error(
                    f"本地事件处理器执行失败: {event_type.__name__}, error: {str(e)}",
                    exc_info=True
                )
        
        await self._event_bus.publish(event)


_event_bus: Optional[IEventBus] = None


def get_event_bus() -> IEventBus:
    global _event_bus
    if _event_bus is None:
        _event_bus = InMemoryEventBus()
    return _event_bus


def set_event_bus(bus: IEventBus) -> None:
    global _event_bus
    _event_bus = bus
