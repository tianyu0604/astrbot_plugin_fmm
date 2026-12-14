from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote_plus

import yaml

BACKEND_ROOT = Path(__file__).resolve().parent.parent


def _duration_seconds(value: object, default: int) -> int:
    if isinstance(value, (int, float)):
        return int(value)
    if not isinstance(value, str):
        return default
    matched = re.fullmatch(r"\s*(\d+)\s*(ms|s|m|h)?\s*", value)
    if not matched:
        return default
    amount = int(matched.group(1))
    unit = matched.group(2) or "s"
    return amount * {"ms": 0.001, "s": 1, "m": 60, "h": 3600}[unit] if unit != "ms" else amount // 1000


@dataclass(frozen=True)
class MySQLConfig:
    host: str
    port: int
    username: str
    password: str
    database: str
    max_open_conns: int = 100
    max_idle_conns: int = 20
    conn_max_lifetime: str = "1h"
    timezone: str = "Asia/Shanghai"
    parse_time: bool = True

    @property
    def url(self) -> str:
        return (
            f"mysql+pymysql://{quote_plus(self.username)}:{quote_plus(self.password)}"
            f"@{self.host}:{self.port}/{self.database}?charset=utf8mb4"
        )

    @property
    def max_lifetime_seconds(self) -> int:
        return _duration_seconds(self.conn_max_lifetime, 3600)


@dataclass(frozen=True)
class RedisConfig:
    host: str
    port: int
    password: str = ""
    db: int = 0
    pool_size: int = 30
    min_idle_conns: int = 10
    dial_timeout: str = "5s"
    read_timeout: str = "3s"
    write_timeout: str = "3s"

    @property
    def socket_timeout(self) -> float:
        return float(_duration_seconds(self.read_timeout, 3))

    @property
    def socket_connect_timeout(self) -> float:
        return float(_duration_seconds(self.dial_timeout, 5))


@dataclass(frozen=True)
class ServerConfig:
    host: str = "0.0.0.0"
    port: int = 6664


@dataclass(frozen=True)
class LogConfig:
    level: str = "info"
    format: str = "json"


@dataclass(frozen=True)
class AuthConfig:
    web_password: str = ""
    session_ttl_seconds: int = 8 * 3600
    cookie_name: str = "fmm_session"
    cookie_secure: bool = False
    password_file: Path = field(default_factory=lambda: BACKEND_ROOT / "data" / "admin_password.txt")


@dataclass(frozen=True)
class Config:
    env: str
    server: ServerConfig
    mysql: MySQLConfig
    member_mysql: MySQLConfig
    redis: RedisConfig
    log: LogConfig
    auth: AuthConfig


def _mysql(raw: dict) -> MySQLConfig:
    return MySQLConfig(
        host=str(raw.get("host", "127.0.0.1")),
        port=int(raw.get("port", 3306)),
        username=str(raw.get("username", "root")),
        password=str(raw.get("password", "")),
        database=str(raw.get("database", "")),
        max_open_conns=int(raw.get("max_open_conns", 100)),
        max_idle_conns=int(raw.get("max_idle_conns", 20)),
        conn_max_lifetime=str(raw.get("conn_max_lifetime", "1h")),
        timezone=str(raw.get("timezone", "Asia/Shanghai")),
        parse_time=bool(raw.get("parse_time", True)),
    )


def load_config(env: str | None = None) -> Config:
    selected = (env or os.getenv("ENV") or "dev").strip().lower()
    if selected not in ("dev", "prod"):
        selected = "dev"
    path = BACKEND_ROOT / "configs" / f"{selected}.yaml"
    with path.open(encoding="utf-8") as handle:
        raw = yaml.safe_load(handle) or {}

    database = raw.get("database") or {}
    member_key = "fm_info_test_mysql" if selected == "dev" else "fm_info_mysql"
    auth_raw = raw.get("auth") or {}
    password_file = Path(str(auth_raw.get("password_file") or "data/admin_password.txt"))
    if not password_file.is_absolute():
        password_file = BACKEND_ROOT / password_file

    return Config(
        env=selected,
        server=ServerConfig(
            host=str((raw.get("server") or {}).get("host", "0.0.0.0")),
            port=int((raw.get("server") or {}).get("port", 6664 if selected == "dev" else 6665)),
        ),
        mysql=_mysql(database.get("mysql") or {}),
        member_mysql=_mysql(database.get(member_key) or {}),
        redis=RedisConfig(
            host=str((database.get("redis") or {}).get("host", "127.0.0.1")),
            port=int((database.get("redis") or {}).get("port", 6379)),
            password=str((database.get("redis") or {}).get("password", "")),
            db=int((database.get("redis") or {}).get("db", 0)),
            pool_size=int((database.get("redis") or {}).get("pool_size", 30)),
            min_idle_conns=int((database.get("redis") or {}).get("min_idle_conns", 10)),
            dial_timeout=str((database.get("redis") or {}).get("dial_timeout", "5s")),
            read_timeout=str((database.get("redis") or {}).get("read_timeout", "3s")),
            write_timeout=str((database.get("redis") or {}).get("write_timeout", "3s")),
        ),
        log=LogConfig(
            level=str((raw.get("log") or {}).get("level", "info")),
            format=str((raw.get("log") or {}).get("format", "json")),
        ),
        auth=AuthConfig(
            web_password=os.getenv("FMM_WEB_PASSWORD", str(auth_raw.get("web_password", ""))),
            session_ttl_seconds=int(auth_raw.get("session_ttl_seconds", 8 * 3600)),
            cookie_name=str(auth_raw.get("cookie_name", "fmm_session")),
            cookie_secure=bool(auth_raw.get("cookie_secure", False)),
            password_file=password_file,
        ),
    )
