from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body, Depends

from ...domain.errors import DomainError
from ...domain.models import ExportPreviewRequest, ExportRequest
from ...web.response import ok
from ..dependencies import export_service

router = APIRouter(prefix="/export_roster")


def _preview_request(payload: dict[str, Any]) -> ExportPreviewRequest:
    filter_value = payload.get("filter")
    selected = payload.get("selectedFields")
    rules = payload.get("sortRules")
    if filter_value is not None and not isinstance(filter_value, dict):
        raise DomainError("筛选条件格式错误")
    if selected is not None and not isinstance(selected, list):
        raise DomainError("导出字段格式错误")
    if rules is not None and not isinstance(rules, list):
        raise DomainError("排序规则格式错误")
    return ExportPreviewRequest(
        filter=filter_value or {},
        selected_fields=selected or [],
        sort_rules=rules or [],
    )


@router.get("/getExportLists")
def get_export_lists(service: Any = Depends(export_service)) -> dict[str, Any]:
    return ok(service.get_history_list(), "查看导出历史列表成功")


@router.post("/getExportHistoryDetail")
def get_export_history_detail(
    payload: dict[str, Any] = Body(...), service: Any = Depends(export_service)
) -> dict[str, Any]:
    return ok(service.get_history(str(payload.get("id") or "")), "加载成功")


@router.post("/deleteExportHistory")
def delete_export_history(
    payload: dict[str, Any] = Body(...), service: Any = Depends(export_service)
) -> dict[str, Any]:
    service.delete_history(str(payload.get("id") or ""))
    return ok(None, "删除成功")


@router.post("/getExportPreview")
def get_export_preview(
    payload: dict[str, Any] = Body(...), service: Any = Depends(export_service)
) -> dict[str, Any]:
    return ok(service.get_preview(_preview_request(payload)), "查询成功")


@router.post("/saveExportHistory")
def save_export_history(
    payload: dict[str, Any] = Body(...), service: Any = Depends(export_service)
) -> dict[str, Any]:
    request = _preview_request(payload)
    service.save_preview(
        ExportRequest(
            title=str(payload.get("title") or ""),
            filter=request.filter,
            selected_fields=request.selected_fields,
            sort_rules=request.sort_rules,
        )
    )
    return ok(None, "保存成功")


@router.get("/getUsedOptions")
def get_used_options(service: Any = Depends(export_service)) -> dict[str, Any]:
    return ok(service.get_used_options(), "查询成功")
