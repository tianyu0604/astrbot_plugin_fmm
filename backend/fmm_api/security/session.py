from __future__ import annotations

import hmac
import secrets
import time
from pathlib import Path
from typing import Any


class PasswordManager:
    def __init__(self, configured: str, password_file: Path):
        self.password_file = Path(password_file)
        self.configured = configured
        self._resolved: str | None = None

    @property
    def password(self) -> str:
        if self._resolved is None:
            self._resolved = self._resolve(self.configured)
        return self._resolved

    def _resolve(self, configured: str) -> str:
        if configured:
            self._require(configured)
            return configured
        if self.password_file.exists():
            password = self.password_file.read_text(encoding="utf-8").strip()
            self._require(password)
            return password
        password = secrets.token_urlsafe(24)
        self.password_file.parent.mkdir(parents=True, exist_ok=True)
        self.password_file.write_text(password + "\n", encoding="utf-8")
        try:
            self.password_file.chmod(0o600)
        except OSError:
            pass
        return password

    @staticmethod
    def _require(password: str) -> None:
        if len(password) < 12:
            raise ValueError("管理密码至少需要 12 位")

    def verify(self, supplied: Any) -> bool:
        if not isinstance(supplied, str):
            return False
        return hmac.compare_digest(supplied.encode(), self.password.encode())


class SessionStore:
    def __init__(self, redis_gateway: Any, ttl_seconds: int):
        self.redis = redis_gateway
        self.ttl = ttl_seconds
        self.memory: dict[str, float] = {}

    def create(self) -> str:
        token = secrets.token_urlsafe(32)
        self.memory[token] = time.monotonic() + self.ttl
        if self.redis and self.redis.available:
            try:
                self.redis.client.setex(f"fmm:session:{token}", self.ttl, "1")
            except Exception:
                pass
        return token

    def exists(self, token: str) -> bool:
        if not token:
            return False
        if self.redis and self.redis.available:
            try:
                if self.redis.client.exists(f"fmm:session:{token}"):
                    return True
            except Exception:
                pass
        expiry = self.memory.get(token)
        if expiry is None:
            return False
        if expiry <= time.monotonic():
            self.memory.pop(token, None)
            return False
        return True

    def delete(self, token: str) -> None:
        if not token:
            return
        if self.redis and self.redis.available:
            try:
                self.redis.client.delete(f"fmm:session:{token}")
            except Exception:
                pass
        self.memory.pop(token, None)


class LoginLimiter:
    def __init__(self, max_attempts: int = 8, window_seconds: int = 300, global_max: int = 100):
        self.max_attempts = max_attempts
        self.window = window_seconds
        self.global_max = global_max
        self.failures: dict[str, list[float]] = {}

    def check(self, peer: str) -> None:
        now = time.monotonic()
        self._prune(now)
        attempts = self.failures.get(peer, [])
        if len(attempts) >= self.max_attempts or sum(map(len, self.failures.values())) >= self.global_max:
            raise PermissionError("登录尝试过多，请稍后重试")

    def record(self, peer: str) -> None:
        self.failures.setdefault(peer, []).append(time.monotonic())

    def _prune(self, now: float) -> None:
        for key in list(self.failures):
            self.failures[key] = [value for value in self.failures[key] if now - value < self.window]
            if not self.failures[key]:
                del self.failures[key]


class ApiRateLimiter:
    def __init__(self, redis_gateway: Any, limit: int = 50):
        self.redis = redis_gateway
        self.limit = limit

    def check(self, peer: str) -> None:
        if not self.redis or not self.redis.available:
            return
        minute = int(time.time() // 60)
        key = f"fmm:rate:{peer}:{minute}"
        try:
            count = int(self.redis.client.incr(key))
            if count == 1:
                self.redis.client.expire(key, 60)
        except Exception:
            return
        if count > self.limit:
            raise PermissionError("请求过于频繁，请稍后再试")
