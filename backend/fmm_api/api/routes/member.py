from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body, Depends, Query

from ...domain.errors import DomainError
from ...domain.models import MemberFilter
from ...web.response import ok
from ..dependencies import member_service

router = APIRouter(prefix="/member")


@router.get("/getMembers")
def get_members(
    page: int = Query(1),
    pageSize: int = Query(20),
    keyword: str = Query(""),
    sex: str = Query(""),
    memberState: str = Query(""),
    service: Any = Depends(member_service),
) -> dict[str, Any]:
    result = service.list_members(MemberFilter(keyword, sex, memberState), page, pageSize)
    return ok(result, "查询成功")


@router.post("/batchMembers")
def batch_members(
    payload: dict[str, Any] = Body(...), service: Any = Depends(member_service)
) -> dict[str, Any]:
    members = payload.get("members")
    if not isinstance(members, list):
        raise DomainError("请求参数错误")
    result = service.batch_create(members)
    if result.success_count == 0:
        msg = "没有成员被导入"
    elif result.success_count < len(members):
        msg = (
            f"成功导入：{result.success_count}条\n"
            f"重名跳过：{len(result.duplicated)}条\n"
            f"解析错误：{len(result.parse_errors)}个"
        )
    else:
        msg = "成员档案已添加"
    return ok(result.to_payload(), msg)


@router.post("/updateMember")
def update_member(
    payload: dict[str, Any] = Body(...), service: Any = Depends(member_service)
) -> dict[str, Any]:
    service.update_member(
        str(payload.get("id") or ""),
        payload.get("updateDate") if isinstance(payload.get("updateDate"), dict) else {},
        str(payload.get("reason") or ""),
    )
    return ok(None, "成员档案已更新")


@router.delete("/member/{member_id}")
def delete_member_path(member_id: str, service: Any = Depends(member_service)) -> dict[str, Any]:
    service.delete_member(member_id)
    return ok(None, "成员档案已删除")


@router.post("/deleteMember")
def delete_member(
    payload: dict[str, Any] = Body(...), service: Any = Depends(member_service)
) -> dict[str, Any]:
    service.delete_member(str(payload.get("id") or ""))
    return ok(None, "成员档案已删除")


@router.post("/getHistory")
def get_history(
    payload: dict[str, Any] = Body(...), service: Any = Depends(member_service)
) -> dict[str, Any]:
    return ok(service.get_history(str(payload.get("id") or "")), "查询成功")
