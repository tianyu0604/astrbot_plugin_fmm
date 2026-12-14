from __future__ import annotations

import math
from datetime import datetime
from typing import Any
from uuid import uuid4

from ..common.time import now
from ..domain.constants import (
    DEFAULT_MEMBER_PASSWORD,
    MEMBER_REQUIRED,
    STATUS_FIELD_DELETIONS,
)
from ..domain.errors import DomainError
from ..domain.models import (
    BatchCreateResult,
    MemberArchive,
    MemberArchiveHistory,
    MemberFilter,
    ParseError,
    UsedOptions,
)
from ..domain.validators import (
    crop_photo,
    is_empty_image_value,
    normalize_date_value,
    normalize_member_dates,
    validate_member_request,
)


class MemberService:
    def __init__(self, repository: Any, archive_repository: Any, session_factory: Any):
        self.repository = repository
        self.archive_repository = archive_repository
        self.session_factory = session_factory

    def batch_create(self, requests: list[dict[str, Any]]) -> BatchCreateResult:
        if not isinstance(requests, list) or not requests:
            raise DomainError("没有需要新增的成员")
        result = BatchCreateResult()
        names = [str(item.get("memberName") or "") for item in requests]
        seen_ids: set[str] = set()
        seen_phones: set[str] = set()
        members: list[MemberArchive] = []
        with self.session_factory() as session:
            with session.begin():
                available_names = set(self.repository.missing_names(session, names))
                for index, request in enumerate(requests):
                    if not isinstance(request, dict):
                        result.parse_errors.append(ParseError(index, "成员数据格式错误"))
                        continue
                    name = str(request.get("memberName") or "")
                    if name not in available_names:
                        result.duplicated.append(name)
                        continue
                    payload = dict(request)
                    problems: list[str] = []
                    try:
                        payload = normalize_member_dates(payload)
                    except DomainError as exc:
                        problems.append(str(exc))
                    problems.extend(validate_member_request(payload))
                    member_id = str(payload.get("memberId") or "")
                    phone = str(payload.get("memberPhone") or "")
                    if member_id in seen_ids:
                        problems.append("本批次团队籍号重复")
                    if phone in seen_phones:
                        problems.append("本批次电话重复")
                    validated, field_errors = self._validate_custom_fields(
                        session, payload.get("customFields")
                    )
                    problems.extend(field_errors)
                    if problems:
                        for message in problems:
                            result.parse_errors.append(ParseError(index, message))
                        continue
                    payload["customFields"] = validated
                    member = MemberArchive.from_payload(payload)
                    member.member_pwd = DEFAULT_MEMBER_PASSWORD
                    members.append(member)
                    available_names.discard(name)
                    seen_ids.add(member_id)
                    seen_phones.add(phone)
                if members:
                    self.repository.batch_create(session, members)
                    self._mark_used_custom_fields(session, members)
        result.success_count = len(members)
        return result

    def list_members(self, filter: MemberFilter, page: int, page_size: int) -> dict[str, Any]:
        filter.keyword = filter.keyword.strip()
        filter.sex = filter.sex.strip()
        filter.member_state = filter.member_state.strip()
        if filter.sex and filter.sex not in ("男", "女", "未知"):
            raise DomainError("性别筛选值必须是男、女或未知")
        if filter.member_state not in ("", "在职", "劝退", "光荣退休"):
            raise DomainError("状态筛选值必须是在职、劝退或光荣退休")
        with self.session_factory() as session:
            page_result = self.repository.page(session, filter, page, page_size)
            fields = self.archive_repository.list_fields(session)
        members = [
            self._format_member(member, fields) for member in page_result.members
        ]
        return {
            "members": members,
            "page": page_result.page,
            "pageSize": page_result.page_size,
            "total": page_result.total,
            "totalPages": page_result.total_pages,
        }

    def update_member(self, member_id: str, update_data: dict[str, Any], reason: str) -> None:
        if not member_id.strip():
            raise DomainError("成员籍号不能为空")
        if not isinstance(update_data, dict) or not update_data:
            raise DomainError("修改内容不能为空")
        with self.session_factory() as session:
            with session.begin():
                original = self.repository.get_by_id(session, member_id, lock=True)
                if original is None:
                    raise DomainError("成员不存在")
                original_values = original.to_payload()
                values = original.to_payload()
                before: dict[str, Any] = {}
                after: dict[str, Any] = {}
                for key, value in update_data.items():
                    if key not in values or key == "memberId":
                        raise DomainError(f"字段{key}不允许修改")
                    if value is None and key not in {
                        "memberGroup",
                        "memberJob",
                        "memberProfessionalTitle",
                        "memberAchi",
                        "stopTime",
                        "memberPhoto",
                        "codeName",
                    }:
                        raise DomainError(f"字段{key}不能为null")
                    if key == "customFields":
                        if not isinstance(value, dict):
                            raise DomainError("customFields必须是对象")
                        validated, problems = self._validate_custom_fields(session, value)
                        if problems:
                            raise DomainError(";".join(problems))
                        merged = dict(original.custom_fields)
                        custom_before: dict[str, Any] = {}
                        custom_after: dict[str, Any] = {}
                        for field_id, new_value in validated.items():
                            old_value = merged.get(field_id)
                            if field_id not in merged or old_value != new_value:
                                custom_before[field_id] = old_value
                                custom_after[field_id] = new_value
                                merged[field_id] = new_value
                        if custom_after:
                            before[key] = custom_before
                            after[key] = custom_after
                            values[key] = merged
                        continue
                    if value is not None and not isinstance(value, str):
                        raise DomainError(f"字段{key}必须是字符串")
                    if key in ("createTime", "stopTime") and value is not None:
                        text = value
                        if key == "createTime" or str(text).strip():
                            value = normalize_date_value(str(text), key == "stopTime")
                    if values.get(key) != value:
                        before[key] = values.get(key)
                        after[key] = value
                        values[key] = value
                problems = validate_member_request(values)
                # 历史数据里可能缺失 QQ/邮箱等必填项，编辑其他字段时不应因此被阻塞；
                # 原本为空的必填项保持为空可以，改成空值仍会被拦截。
                legacy_empty = {
                    key
                    for key in MEMBER_REQUIRED
                    if not str(original_values.get(key) or "").strip()
                }
                if legacy_empty:
                    blocked = {f"{key}不能为空" for key in legacy_empty}
                    problems = [problem for problem in problems if problem not in blocked]
                if problems:
                    raise DomainError(";".join(problems))
                if not after:
                    return
                updated = MemberArchive.from_payload(values)
                self.repository.update(session, updated)
                history = MemberArchiveHistory(
                    id=str(uuid4()),
                    member_id=member_id,
                    reason=reason,
                    before_date=before,
                    after_date=after,
                    update_time=now(),
                )
                self.repository.add_history(session, history)
                self._mark_used_custom_fields(session, [updated])

    def delete_member(self, member_id: str) -> None:
        if not member_id.strip():
            raise DomainError("成员籍号不能为空")
        with self.session_factory() as session:
            with session.begin():
                if not self.repository.delete(session, member_id):
                    raise DomainError("删除失败: 成员不存在")

    def get_member(self, member_id: str) -> dict[str, Any]:
        if not member_id.strip():
            raise DomainError("成员籍号不能为空")
        with self.session_factory() as session:
            member = self.repository.get_by_id(session, member_id)
            if member is None:
                raise DomainError("成员不存在")
            fields = self.archive_repository.list_fields(session)
        return self._format_member(member, fields)

    def get_history(self, member_id: str) -> list[dict[str, Any]]:
        if not member_id.strip():
            raise DomainError("成员籍号不能为空")
        with self.session_factory() as session:
            records = self.repository.history(session, member_id)
            fields = self.archive_repository.list_fields(session)
        names = {field.id: field.name for field in fields}
        types = {field.id: field.type for field in fields}
        result = []
        for record in records:
            before = self._filter_image_fields(record.after_date, record.before_date, types)
            after = self._filter_image_fields(record.before_date, record.after_date, types)
            result.append(
                {
                    "id": record.id,
                    "memberId": record.member_id,
                    "reason": record.reason,
                    "beforeDate": self._convert_history_fields(before, names),
                    "afterDate": self._convert_history_fields(after, names),
                    "updateTime": self._history_time(record.update_time),
                }
            )
        return result

    def radio_options(self) -> list[UsedOptions]:
        with self.session_factory() as session:
            fields = self.archive_repository.radio_options(session)
        return [
            UsedOptions(
                id=field.id,
                name=field.name,
                options=list(field.options or []),
            )
            for field in fields
        ]

    def _mark_used_custom_fields(self, session: Any, members: list[MemberArchive]) -> None:
        ids: list[str] = []
        seen: set[str] = set()
        for member in members:
            for field_id in member.custom_fields:
                if field_id and field_id not in seen:
                    seen.add(field_id)
                    ids.append(field_id)
        if ids:
            self.archive_repository.mark_used(session, ids)

    def _format_member(self, member: MemberArchive, fields: list[Any]) -> dict[str, Any]:
        response = member.to_payload()
        filtered = {
            field.id: member.custom_fields[field.id]
            for field in fields
            if field.id in member.custom_fields
        }
        for field_id in STATUS_FIELD_DELETIONS.get(member.member_state, ()):
            filtered.pop(field_id, None)
        response["customFields"] = filtered
        return response

    def _validate_custom_fields(self, session: Any, fields: Any) -> tuple[dict[str, Any], list[str]]:
        validated: dict[str, Any] = {}
        if not fields:
            return validated, []
        if not isinstance(fields, dict):
            return {}, ["自定义字段格式错误"]
        configs = self.archive_repository.list_fields(session)
        by_id = {field.id: field for field in configs}
        problems: list[str] = []
        for field_id, value in fields.items():
            config = by_id.get(str(field_id))
            if config is None:
                continue
            try:
                parsed = self._validate_field_value(value, config)
            except DomainError as exc:
                problems.append(str(exc))
                continue
            validated[str(field_id)] = parsed
        return validated, problems

    def _validate_field_value(self, value: Any, config: Any) -> Any:
        if value is None:
            if config.type == "images":
                return []
            return None

        def invalid() -> None:
            raise DomainError(f"字段{config.name}的值或类型无效")

        if config.type in ("text", "radio", "date"):
            if not isinstance(value, str):
                invalid()
            if config.type == "date" and value != "":
                try:
                    datetime.strptime(value, "%Y-%m-%d")
                except ValueError:
                    invalid()
            if config.type == "radio" and config.options:
                if value not in config.options:
                    invalid()
            return value
        if config.type == "number":
            if isinstance(value, bool):
                invalid()
            if isinstance(value, float):
                return value if math.isfinite(value) else invalid()
            if isinstance(value, int):
                return float(value)
            if isinstance(value, str):
                if not value.strip():
                    return None
                try:
                    parsed = float(value)
                except ValueError:
                    invalid()
                return parsed if math.isfinite(parsed) else invalid()
            invalid()
        if config.type == "images":
            images: list[str] = []
            if isinstance(value, str):
                if value:
                    images.append(value)
            elif isinstance(value, list):
                if not all(isinstance(item, str) for item in value):
                    invalid()
                images = list(value)
            else:
                invalid()
            if len(images) > 9:
                invalid()
            return crop_photo(images)
        return value

    @staticmethod
    def _filter_image_fields(
        compare: dict[str, Any] | None,
        current: dict[str, Any] | None,
        field_types: dict[str, str],
    ) -> dict[str, Any] | None:
        if current is None:
            return None
        result: dict[str, Any] = {}
        compare = compare or {}
        for key, value in current.items():
            if key in ("photo", "memberPhoto"):
                if not is_empty_image_value(value) or not is_empty_image_value(compare.get(key)):
                    result[key] = value
                continue
            if key != "customFields":
                result[key] = value
                continue
            fields = value if isinstance(value, dict) else {}
            compared_fields = compare.get(key) if isinstance(compare.get(key), dict) else {}
            filtered = {}
            for field_id, field_value in fields.items():
                if (
                    field_types.get(field_id) == "images"
                    and is_empty_image_value(field_value)
                    and is_empty_image_value(compared_fields.get(field_id))
                ):
                    continue
                filtered[field_id] = field_value
            if filtered:
                result[key] = filtered
        return result or None

    @staticmethod
    def _convert_history_fields(data: dict[str, Any] | None, names: dict[str, str]) -> dict[str, Any] | None:
        if data is None:
            return None
        result: dict[str, Any] = {}
        for key, value in data.items():
            if key == "customFields" and isinstance(value, dict):
                result[key] = {names.get(field_id, field_id): field_value for field_id, field_value in value.items()}
            else:
                result[key] = value
        return result

    @staticmethod
    def _history_time(value: datetime | None) -> str:
        if value is None:
            return ""
        return f"{value.year}/{value.month}/{value.day} {value:%H:%M:%S}"
