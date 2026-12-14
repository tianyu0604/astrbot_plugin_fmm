from __future__ import annotations

from typing import Any

from fastapi import HTTPException, Request

from ..domain.errors import Unauthorized


def peer(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def require_session(request: Request) -> None:
    settings = request.app.state.settings
    token = request.cookies.get(settings.auth.cookie_name, "")
    if not request.app.state.session_store.exists(token):
        raise Unauthorized("请先登录")


def check_rate_limit(request: Request) -> None:
    try:
        request.app.state.api_limiter.check(peer(request))
    except PermissionError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc


def archive_service(request: Request) -> Any:
    return request.app.state.archive_service


def member_service(request: Request) -> Any:
    return request.app.state.member_service


def export_service(request: Request) -> Any:
    return request.app.state.export_service
