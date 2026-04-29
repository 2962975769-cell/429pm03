from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Dict, Any, List
import logging

from domain import (
    DomainEvent,
    CapsuleCreated, CapsuleUnlocked,
    TriggerConditionCreated, TriggerActivated,
    MediaAdded,
    UserLoggedIn, UserProfileUpdated
)
from application import IEventBus, InMemoryEventBus

logger = logging.getLogger(__name__)


class IEventHandler:
    
    async def handle(self, event: DomainEvent) -> None:
        pass


@dataclass
class CapsuleUnlockedNotificationHandler(IEventHandler):
    
    async def handle(self, event: DomainEvent) -> None:
        if not isinstance(event, CapsuleUnlocked):
            return
        
        logger.info(
            f"[事件处理] 胶囊解锁通知: "
            f"capsule_id={event.capsule_id}, "
            f"user_id={event.user_id}, "
            f"trigger_type={event.trigger_type}"
        )
        
        await self._send_push_notification(event)
    
    async def _send_push_notification(self, event: CapsuleUnlocked) -> None:
        trigger_messages = {
            "date": "时光流逝，约定的日子到了",
            "location": "你来到了约定的地点",
            "weather": "天气正好，适合打开这份记忆",
            "steps": "走过的路，让这份记忆苏醒",
            "combined": "所有条件都已满足"
        }
        
        message = trigger_messages.get(event.trigger_type, "有一份记忆等待你打开")
        
        logger.info(f"[推送通知] {message}")
        
        # TODO: 集成微信订阅消息
        # await self._send_wechat_subscribe_message(event, message)


@dataclass
class CapsuleCreatedLoggingHandler(IEventHandler):
    
    async def handle(self, event: DomainEvent) -> None:
        if not isinstance(event, CapsuleCreated):
            return
        
        logger.info(
            f"[事件处理] 胶囊创建: "
            f"capsule_id={event.capsule_id}, "
            f"owner_id={event.owner_id}, "
            f"title={event.title}"
        )
        
        if event.recipient_name:
            logger.info(f"  收件人: {event.recipient_name} (recipient_id={event.recipient_id})")


@dataclass
class TriggerActivatedLoggingHandler(IEventHandler):
    
    async def handle(self, event: DomainEvent) -> None:
        if not isinstance(event, TriggerActivated):
            return
        
        logger.info(
            f"[事件处理] 触发条件激活: "
            f"trigger_id={event.trigger_id}, "
            f"capsule_id={event.capsule_id}, "
            f"trigger_type={event.trigger_type}, "
            f"activated_at={event.activated_at}"
        )


@dataclass
class UserActivityLoggingHandler(IEventHandler):
    
    async def handle(self, event: DomainEvent) -> None:
        if isinstance(event, UserLoggedIn):
            logger.info(
                f"[事件处理] 用户登录: "
                f"user_id={event.user_id}, "
                f"openid={event.openid[:8]}..."
            )
        
        elif isinstance(event, UserProfileUpdated):
            logger.info(
                f"[事件处理] 用户资料更新: "
                f"user_id={event.user_id}, "
                f"updated_fields={event.updated_fields}"
            )


@dataclass
class MediaAddedLoggingHandler(IEventHandler):
    
    async def handle(self, event: DomainEvent) -> None:
        if not isinstance(event, MediaAdded):
            return
        
        logger.info(
            f"[事件处理] 媒体添加: "
            f"media_id={event.media_id}, "
            f"capsule_id={event.capsule_id}, "
            f"media_type={event.media_type}"
        )


class EventHandlerRegistry:
    
    def __init__(self):
        self._handlers: Dict[type, List[IEventHandler]] = {}
    
    def register(self, event_type: type, handler: IEventHandler) -> None:
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)
        logger.debug(f"注册事件处理器: {event_type.__name__} -> {handler.__class__.__name__}")
    
    def get_handlers(self, event_type: type) -> List[IEventHandler]:
        handlers = []
        
        for etype, hlist in self._handlers.items():
            if issubclass(event_type, etype) or event_type == etype:
                handlers.extend(hlist)
        
        return handlers


def setup_event_handlers(event_bus: Optional[IEventBus] = None) -> None:
    if event_bus is None:
        from application import get_event_bus
        event_bus = get_event_bus()
    
    registry = EventHandlerRegistry()
    
    registry.register(CapsuleUnlocked, CapsuleUnlockedNotificationHandler())
    registry.register(CapsuleCreated, CapsuleCreatedLoggingHandler())
    registry.register(TriggerActivated, TriggerActivatedLoggingHandler())
    registry.register(UserLoggedIn, UserActivityLoggingHandler())
    registry.register(UserProfileUpdated, UserActivityLoggingHandler())
    registry.register(MediaAdded, MediaAddedLoggingHandler())
    
    async def event_dispatcher(event: DomainEvent):
        handlers = registry.get_handlers(type(event))
        for handler in handlers:
            try:
                await handler.handle(event)
            except Exception as e:
                logger.error(
                    f"事件处理器执行失败: {type(event).__name__} -> {handler.__class__.__name__}, error: {str(e)}",
                    exc_info=True
                )
    
    from domain import (
        CapsuleCreated, CapsuleUnlocked,
        TriggerConditionCreated, TriggerActivated,
        MediaAdded, UserLoggedIn, UserProfileUpdated
    )
    
    all_event_types = [
        CapsuleCreated, CapsuleUnlocked,
        TriggerConditionCreated, TriggerActivated,
        MediaAdded, UserLoggedIn, UserProfileUpdated,
        DomainEvent
    ]
    
    for event_type in all_event_types:
        event_bus.subscribe(event_type, event_dispatcher)
    
    logger.info("事件处理器已初始化完成")
