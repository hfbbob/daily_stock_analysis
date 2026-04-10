# -*- coding: utf-8 -*-
"""
===================================
 健康检查接口
===================================

职责：
1. 提供 /api/v1/health 健康检查接口
2. 用于负载均衡器和监控系统
"""

import logging
from datetime import datetime

from fastapi import APIRouter

from api.v1.schemas.common import HealthResponse

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """
    健康检查接口
    
    用于负载均衡器或监控系统检查服务状态
    
    Returns:
        HealthResponse: 包含服务状态、时间戳和依赖组件状态
    """
    dependencies = {}

    # Check database connectivity
    try:
        from src.storage import get_db
        db = get_db()
        db.ping(reconnect=True, attempts=1, delay=0)
        dependencies["database"] = "ok"
    except Exception as e:
        logger.warning("Health check: database check failed: %s", e)
        dependencies["database"] = f"error: {type(e).__name__}"

    # Check config is loadable
    try:
        from src.config import get_config
        get_config()
        dependencies["config"] = "ok"
    except Exception as e:
        logger.warning("Health check: config check failed: %s", e)
        dependencies["config"] = f"error: {type(e).__name__}"

    # Determine overall status
    all_ok = all(v == "ok" for v in dependencies.values())
    status = "ok" if all_ok else "degraded"

    return HealthResponse(
        status=status,
        timestamp=datetime.now().isoformat(),
        dependencies=dependencies,
    )
