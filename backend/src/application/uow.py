from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional, List, Any
from contextlib import AbstractAsyncContextManager

from domain.events import DomainEvent


class IUnitOfWork(ABC):
    
    @property
    @abstractmethod
    def users(self):
        pass
    
    @property
    @abstractmethod
    def capsules(self):
        pass
    
    @property
    @abstractmethod
    def trigger_conditions(self):
        pass
    
    @property
    @abstractmethod
    def media(self):
        pass
    
    @abstractmethod
    async def commit(self) -> None:
        pass
    
    @abstractmethod
    async def rollback(self) -> None:
        pass
    
    @abstractmethod
    def register_event(self, event: DomainEvent) -> None:
        pass
    
    @abstractmethod
    def get_events(self) -> List[DomainEvent]:
        pass
    
    @abstractmethod
    def clear_events(self) -> None:
        pass


class IUnitOfWorkFactory(ABC):
    
    @abstractmethod
    def create(self) -> AbstractAsyncContextManager[IUnitOfWork]:
        pass
