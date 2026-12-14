from __future__ import annotations

import logging

import redis

from ..config import RedisConfig

logger = logging.getLogger(__name__)


class RedisGateway:
    def __init__(self, config: RedisConfig):
        self.client = redis.Redis(
            host=config.host,
            port=config.port,
            password=config.password or None,
            db=config.db,
            decode_responses=True,
            socket_timeout=config.socket_timeout,
            socket_connect_timeout=config.socket_connect_timeout,
            max_connections=config.pool_size,
        )
        self.available = False
        try:
            self.client.ping()
        except Exception as exc:  # pragma: no cover - depends on local services
            logger.warning("Redis unavailable: %s", exc)
        else:
            self.available = True

    def close(self) -> None:
        self.client.close()
