from __future__ import annotations

from typing import Any

from fastapi.responses import JSONResponse


def payload(code: int, msg: str, data: Any = None) -> dict[str, Any]:
    return {"code": code, "msg": msg, "data": data}


def ok(data: Any = None, msg: str = "成功") -> dict[str, Any]:
    return payload(200, msg, data)


def fail(code: int, msg: str, data: Any = None) -> dict[str, Any]:
    return payload(code, msg, data)


def json_ok(data: Any = None, msg: str = "成功") -> JSONResponse:
    return JSONResponse(ok(data, msg))


def json_fail(code: int, msg: str, status_code: int | None = None) -> JSONResponse:
    return JSONResponse(fail(code, msg), status_code=status_code or code)
