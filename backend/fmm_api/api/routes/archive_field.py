from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body, Depends

from ...domain.errors import DomainError
from ...web.response import ok
from ..dependencies import archive_service

router = APIRouter(prefix="/archive_field")


@router.get("/getCustomFields")
def get_custom_fields(service: Any = Depends(archive_service)) -> dict[str, Any]:
    return ok(service.get_custom_fields(), "查询成功")


@router.post("/saveChanges")
def save_changes(
    payload: dict[str, Any] = Body(...), service: Any = Depends(archive_service)
) -> dict[str, Any]:
    operations = payload.get("operations")
    if not isinstance(operations, list):
        raise DomainError("请求参数错误")
    service.save_changes(operations)
    return ok(None, "所有更改已保存")
