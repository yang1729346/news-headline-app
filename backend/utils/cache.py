import asyncio
import json
from typing import Any, Optional

from redis import asyncio as aioredis

from config.cache_conf import settings

_redis: Optional[aioredis.Redis] = None
_REDIS_AVAILABLE: Optional[bool] = None  # None=未检测, True=可用, False=不可用
_REDIS_TIMEOUT = 2


async def get_redis() -> Optional[aioredis.Redis]:
    global _redis, _REDIS_AVAILABLE

    # 已确定不可用，直接返回 None
    if _REDIS_AVAILABLE is False:
        return None

    if _redis is None:
        _redis = aioredis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
        if settings.REDIS_PASSWORD:
            _redis.connection_pool.connection_kwargs["password"] = settings.REDIS_PASSWORD

        # 首次连接探活
        try:
            await asyncio.wait_for(_redis.ping(), timeout=_REDIS_TIMEOUT)
            _REDIS_AVAILABLE = True
        except Exception:
            _REDIS_AVAILABLE = False
            await _redis.aclose()
            _redis = None
            return None

    return _redis


async def close_redis():
    global _redis, _REDIS_AVAILABLE
    if _redis is not None:
        try:
            await _redis.aclose()
        except Exception:
            pass
    _redis = None
    _REDIS_AVAILABLE = None


async def get_cache(key: str) -> Optional[Any]:
    r = await get_redis()
    if r is None:
        return None
    try:
        data = await asyncio.wait_for(r.get(key), timeout=_REDIS_TIMEOUT)
        if data is None:
            return None
        return json.loads(data)
    except Exception:
        return None


async def set_cache(key: str, value: Any, ttl: int = 300):
    r = await get_redis()
    if r is None:
        return
    try:
        await asyncio.wait_for(
            r.setex(key, ttl, json.dumps(value, ensure_ascii=False, default=str)),
            timeout=_REDIS_TIMEOUT,
        )
    except Exception:
        pass


async def delete_cache(key: str):
    r = await get_redis()
    if r is None:
        return
    try:
        await asyncio.wait_for(r.delete(key), timeout=_REDIS_TIMEOUT)
    except Exception:
        pass


async def clear_pattern(pattern: str):
    r = await get_redis()
    if r is None:
        return
    try:
        async for key in r.scan_iter(match=pattern):
            await r.delete(key)
    except Exception:
        pass
