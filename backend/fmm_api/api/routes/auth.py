from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body, Request
from fastapi.responses import JSONResponse

from ...domain.errors import Unauthorized
from ...web.response import ok
from ..dependencies import peer

router = APIRouter()


@router.post("/login")
async def login(request: Request, payload: dict[str, Any] = Body(...)) -> JSONResponse:
    limiter = request.app.state.login_limiter
    try:
        limiter.check(peer(request))
    except PermissionError as exc:
        return JSONResponse({"code": 429, "msg": str(exc)}, status_code=429)
    if not request.app.state.password_manager.verify(payload.get("password", "")):
        limiter.record(peer(request))
        raise Unauthorized("密码错误")
    token = request.app.state.session_store.create()
    response = JSONResponse(ok())
    settings = request.app.state.settings
    response.set_cookie(
        settings.auth.cookie_name,
        token,
        httponly=True,
        samesite="strict",
        secure=settings.auth.cookie_secure,
        max_age=settings.auth.session_ttl_seconds,
        path="/",
    )
    return response


@router.post("/logout")
async def logout(request: Request) -> JSONResponse:
    settings = request.app.state.settings
    request.app.state.session_store.delete(request.cookies.get(settings.auth.cookie_name, ""))
    response = JSONResponse(ok())
    response.delete_cookie(settings.auth.cookie_name, path="/")
    return response
