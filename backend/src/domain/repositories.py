from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar, List, Optional, Any

T = TypeVar('T')
ID = TypeVar('ID', int, str)


class IRepository(ABC, Generic[T, ID]):
    
    @abstractmethod
    async def get_by_id(self, entity_id: ID) -> Optional[T]:
        pass
    
    @abstractmethod
    async def get_all(self) -> List[T]:
        pass
    
    @abstractmethod
    async def add(self, entity: T) -> T:
        pass
    
    @abstractmethod
    async def update(self, entity: T) -> T:
        pass
    
    @abstractmethod
    async def delete(self, entity: T) -> None:
        pass


class IUserRepository(IRepository['User', int]):
    
    @abstractmethod
    async def get_by_openid(self, openid: str) -> Optional['User']:
        pass
    
    @abstractmethod
    async def get_by_unionid(self, unionid: str) -> Optional['User']:
        pass


class ICapsuleRepository(IRepository['Capsule', int]):
    
    @abstractmethod
    async def get_by_owner_id(self, owner_id: int, include_relations: bool = True) -> List['Capsule']:
        pass
    
    @abstractmethod
    async def get_by_recipient_id(self, recipient_id: int, include_relations: bool = True) -> List['Capsule']:
        pass
    
    @abstractmethod
    async def get_sealed_capsules_for_recipient(
        self, 
        recipient_id: int, 
        include_relations: bool = True
    ) -> List['Capsule']:
        pass
    
    @abstractmethod
    async def get_by_id_with_relations(self, capsule_id: int) -> Optional['Capsule']:
        pass


class ITriggerConditionRepository(IRepository['TriggerCondition', int]):
    
    @abstractmethod
    async def get_by_capsule_id(self, capsule_id: int) -> List['TriggerCondition']:
        pass
    
    @abstractmethod
    async def get_active_by_capsule_id(self, capsule_id: int) -> List['TriggerCondition']:
        pass


class IMediaRepository(IRepository['Media', int]):
    
    @abstractmethod
    async def get_by_capsule_id(self, capsule_id: int) -> List['Media']:
        pass
    
    @abstractmethod
    async def delete_by_capsule_id(self, capsule_id: int) -> None:
        pass


from domain.entities import User, Capsule, TriggerCondition, Media
