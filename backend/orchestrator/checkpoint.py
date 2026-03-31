"""Redis-backed checkpoint store for workflow state. Keyed by run_id."""

import json
from typing import Any

import redis.asyncio as redis

from core.config import settings

_REDIS: redis.Redis | None = None


async def _get_redis() -> redis.Redis:
    global _REDIS
    if _REDIS is None:
        _REDIS = redis.from_url(settings.REDIS_URL, decode_responses=True)
    return _REDIS


CHECKPOINT_PREFIX = "run:checkpoint:"
CHECKPOINT_TTL = 86400 * 7  # 7 days


async def save_checkpoint(run_id: str, state: dict[str, Any]) -> None:
    r = await _get_redis()
    key = f"{CHECKPOINT_PREFIX}{run_id}"
    await r.set(key, json.dumps(state), ex=CHECKPOINT_TTL)


async def load_checkpoint(run_id: str) -> dict[str, Any] | None:
    r = await _get_redis()
    key = f"{CHECKPOINT_PREFIX}{run_id}"
    data = await r.get(key)
    if data is None:
        return None
    return json.loads(data)


async def delete_checkpoint(run_id: str) -> None:
    r = await _get_redis()
    await r.delete(f"{CHECKPOINT_PREFIX}{run_id}")
