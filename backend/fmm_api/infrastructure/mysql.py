from __future__ import annotations

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from ..config import MySQLConfig


def _build_engine(config: MySQLConfig) -> Engine:
    engine = create_engine(
        config.url,
        pool_size=max(1, config.max_idle_conns),
        max_overflow=max(0, config.max_open_conns - config.max_idle_conns),
        pool_recycle=max(1, config.max_lifetime_seconds),
        pool_pre_ping=True,
        future=True,
    )

    @event.listens_for(engine, "connect")
    def set_timezone(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("SET time_zone = '+08:00'")
        finally:
            cursor.close()

    return engine


class Database:
    def __init__(self, main_config: MySQLConfig, member_config: MySQLConfig):
        self.main_engine = _build_engine(main_config)
        self.member_engine = _build_engine(member_config)
        self._main_factory = sessionmaker(
            bind=self.main_engine, autoflush=False, expire_on_commit=False, future=True
        )
        self._member_factory = sessionmaker(
            bind=self.member_engine, autoflush=False, expire_on_commit=False, future=True
        )

    def main_session(self) -> Session:
        return self._main_factory()

    def member_session(self) -> Session:
        return self._member_factory()

    def ping(self) -> None:
        with self.main_engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1")
        with self.member_engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1")

    def close(self) -> None:
        self.main_engine.dispose()
        self.member_engine.dispose()
