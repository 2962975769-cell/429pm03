from __future__ import annotations

import os
import sys
import logging
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import settings
from models.database import engine, async_session_maker, init_db
from src import InMemoryEventBus
from src.di import init_container, get_container
from src.api.router_v2 import router as ddd_router

logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    
    await init_db()
    
    event_bus = InMemoryEventBus()
    
    container = init_container(
        session_maker=async_session_maker,
        event_bus=event_bus
    )
    
    app.state.container = container
    
    logger.info("=" * 60)
    logger.info("回声胶囊 - DDD 架构版本")
    logger.info(f"版本: {settings.VERSION}")
    logger.info(f"调试模式: {settings.DEBUG}")
    logger.info("=" * 60)
    logger.info("架构说明:")
    logger.info("  - Domain Layer: 领域层（实体、值对象、聚合根、领域事件）")
    logger.info("  - Application Layer: 应用层（服务、用例、Unit of Work）")
    logger.info("  - Infrastructure Layer: 基础设施层（仓储、外部服务）")
    logger.info("  - Interface Layer: 接口层（API路由）")
    logger.info("=" * 60)
    
    yield
    
    logger.info("应用关闭中...")


app = FastAPI(
    title=f"{settings.APP_NAME} (DDD架构)",
    version=f"{settings.VERSION}-ddd",
    lifespan=lifespan,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    description="""
## 回声胶囊 - 领域驱动设计架构版本

### 架构分层

1. **领域层 (Domain Layer)**
   - 聚合根: `User`, `Capsule`, `TriggerCondition`, `Media`
   - 值对象: `Location`, `TimeRange`, `TriggerConfig`, `TriggerCheckContext`
   - 领域事件: `CapsuleCreated`, `CapsuleUnlocked`, `TriggerActivated`
   - 规格模式: `ISpecification`, 支持 AND/OR/NOT 组合
   - 策略模式: `ITriggerStrategy`, 各类触发算法封装

2. **应用层 (Application Layer)**
   - Unit of Work: 统一事务边界
   - 事件总线: 领域事件发布/订阅
   - 应用服务: 用例编排

3. **基础设施层 (Infrastructure Layer)**
   - SQLAlchemy 仓储实现
   - 外部服务封装（微信、天气、位置）
   - 事件处理器

4. **接口层 (Interface Layer)**
   - FastAPI 路由

### 核心设计模式

- **聚合根**: 封装业务不变量，内部状态保护
- **策略模式**: 消除 `if-elif-else` 条件分支
- **规格模式**: 支持递归组合条件解析树
- **Unit of Work**: 统一事务管理和事件发布
- **事件总线**: 核心业务与副作用解耦
    """
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"全局异常: {str(exc)}", exc_info=True)
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "服务器内部错误" if not settings.DEBUG else str(exc)
        }
    )


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    logger.warning(f"业务逻辑错误: {str(exc)}")
    
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "detail": str(exc)
        }
    )


app.include_router(ddd_router)


@app.get("/")
async def root():
    return {
        "name": f"{settings.APP_NAME} (DDD架构)",
        "version": f"{settings.VERSION}-ddd",
        "architecture": {
            "layers": [
                "Domain Layer (领域层)",
                "Application Layer (应用层)",
                "Infrastructure Layer (基础设施层)",
                "Interface Layer (接口层)"
            ],
            "patterns": [
                "Aggregate Root (聚合根)",
                "Strategy Pattern (策略模式)",
                "Specification Pattern (规格模式)",
                "Unit of Work (工作单元)",
                "Event Bus (事件总线)"
            ]
        },
        "status": "running"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.get("/ddd/info")
async def ddd_info():
    return {
        "architecture": "Domain-Driven Design",
        "layers": {
            "domain": {
                "aggregates": ["User", "Capsule", "TriggerCondition", "Media"],
                "value_objects": ["Location", "TimeRange", "TriggerConfig", "TriggerCheckContext"],
                "domain_events": ["CapsuleCreated", "CapsuleUnlocked", "TriggerActivated", "MediaAdded"],
                "specifications": ["ISpecification", "AndSpecification", "OrSpecification", "NotSpecification"],
                "strategies": ["DateTriggerStrategy", "LocationTriggerStrategy", "WeatherTriggerStrategy", "StepsTriggerStrategy"]
            },
            "application": {
                "services": ["UserService", "CapsuleService", "TriggerService", "MediaService"],
                "uow": "IUnitOfWork / SQLAlchemyUnitOfWork",
                "event_bus": "IEventBus / InMemoryEventBus"
            },
            "infrastructure": {
                "repositories": ["SQLAlchemy*Repository"],
                "external_services": ["WeChatService", "WeatherService", "LocationService"],
                "event_handlers": ["CapsuleUnlockedNotificationHandler", "*LoggingHandler"]
            }
        },
        "benefits": [
            "业务逻辑完全内聚在领域层",
            "策略模式消除冗长条件分支",
            "规格模式支持复杂组合条件",
            "Unit of Work 统一事务边界",
            "事件总线实现核心与副作用解耦",
            "高度可测试性和可扩展性"
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main_ddd:app",
        host="0.0.0.0",
        port=8001,
        reload=settings.DEBUG
    )
