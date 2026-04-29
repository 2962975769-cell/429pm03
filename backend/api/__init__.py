from .auth import router as auth_router
from .users import router as users_router
from .capsules import router as capsules_router
from .triggers import router as triggers_router
from .media import router as media_router

__all__ = [
    "auth_router",
    "users_router",
    "capsules_router",
    "triggers_router",
    "media_router"
]
