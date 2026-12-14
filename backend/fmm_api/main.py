from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .api.router import router
from .application.archive_field_service import ArchiveFieldService
from .application.export_roster_service import ExportRosterService
from .application.member_service import MemberService
from .config import Config, load_config
from .infrastructure.mysql import Database
from .infrastructure.redis import RedisGateway
from .infrastructure.repositories.archive_field_repo import MySQLArchiveFieldRepository
from .infrastructure.repositories.export_roster_repo import MySQLExportRosterRepository
from .infrastructure.repositories.member_repo import MySQLMemberRepository
from .security.session import ApiRateLimiter, LoginLimiter, PasswordManager, SessionStore
from .web.errors import install_exception_handlers
from .web.response import fail, ok

logger = logging.getLogger(__name__)


def create_app(
    settings: Config | None = None,
    database: Any | None = None,
    redis_gateway: Any | None = None,
    services: dict[str, Any] | None = None,
    password_manager: PasswordManager | None = None,
) -> FastAPI:
    settings = settings or load_config()
    database = database or Database(settings.mysql, settings.member_mysql)
    redis_gateway = redis_gateway or RedisGateway(settings.redis)
    if services is None:
        archive_repository = MySQLArchiveFieldRepository()
        member_repository = MySQLMemberRepository(settings.member_mysql.database)
        export_repository = MySQLExportRosterRepository(database)
        archive_service = ArchiveFieldService(archive_repository, database.main_session)
        member_service = MemberService(
            member_repository, archive_repository, database.main_session
        )
        export_service = ExportRosterService(
            export_repository, member_service, database.main_session
        )
        services = {
            "archive": archive_service,
            "member": member_service,
            "export": export_service,
        }
    password_manager = password_manager or PasswordManager(
        settings.auth.web_password, settings.auth.password_file
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        try:
            database.ping()
        except Exception as exc:  # pragma: no cover - depends on local services
            logger.warning("database ping failed at startup: %s", exc)
        yield
        close = getattr(database, "close", None)
        if close:
            close()
        close_redis = getattr(redis_gateway, "close", None)
        if close_redis:
            close_redis()

    app = FastAPI(
        title="FMM Base API",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url=None,
    )
    app.state.settings = settings
    app.state.database = database
    app.state.redis = redis_gateway
    app.state.archive_service = services["archive"]
    app.state.member_service = services["member"]
    app.state.export_service = services["export"]
    app.state.password_manager = password_manager
    app.state.session_store = SessionStore(redis_gateway, settings.auth.session_ttl_seconds)
    app.state.login_limiter = LoginLimiter()
    app.state.api_limiter = ApiRateLimiter(redis_gateway)

    install_exception_handlers(app)
    app.include_router(router)

    @app.middleware("http")
    async def boundary(request: Request, call_next):
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            origin = request.headers.get("origin")
            if origin and urlsplit(origin).netloc != request.headers.get("host", ""):
                return JSONResponse(fail(403, "跨站请求被拒绝"), status_code=403)
            content_length = request.headers.get("content-length", "0")
            content_type = request.headers.get("content-type", "")
            if content_length not in ("", "0") and not content_type.startswith(
                "application/json"
            ):
                return JSONResponse(fail(400, "请求需要使用 JSON"), status_code=400)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: blob: https:; connect-src 'self'; "
            "frame-ancestors 'none'; base-uri 'self'"
        )
        return response

    @app.get("/healthz")
    def healthz() -> dict[str, Any]:
        return ok({"status": "ok"})

    @app.get("/readyz")
    def readyz() -> JSONResponse:
        try:
            database.ping()
        except Exception as exc:
            return JSONResponse(fail(503, str(exc)), status_code=503)
        return JSONResponse(ok({"status": "ready"}))

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    settings = load_config()
    uvicorn.run(app, host=settings.server.host, port=settings.server.port)
