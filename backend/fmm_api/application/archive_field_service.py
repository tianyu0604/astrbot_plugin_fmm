from __future__ import annotations

from typing import Any
from uuid import uuid4

from ..common.time import now
from ..domain.constants import SPECIAL_FIELDS, SPECIAL_ORDERS, SUPPORTED_FIELD_TYPES
from ..domain.errors import DomainError
from ..domain.models import ArchiveField


class ArchiveFieldService:
    def __init__(self, repository: Any, session_factory: Any):
        self.repository = repository
        self.session_factory = session_factory

    def get_custom_fields(self) -> dict[str, Any]:
        with self.session_factory() as session:
            fields = self.repository.list_fields(session)
        return {
            "customFields": [
                field.to_payload(operable=field.id not in SPECIAL_FIELDS) for field in fields
            ]
        }

    def save_changes(self, operations: list[dict[str, Any]]) -> None:
        if not isinstance(operations, list) or not operations:
            raise DomainError("没有需要保存的操作")
        with self.session_factory() as session:
            with session.begin():
                mapping = self._create_id_mapping(operations)
                for operation in operations:
                    if not isinstance(operation, dict):
                        raise DomainError("字段操作格式错误")
                    op_type = operation.get("opType")
                    if op_type == "create":
                        self._create(session, operation, mapping)
                    elif op_type == "update":
                        self._update(session, operation, mapping)
                    elif op_type == "delete":
                        self._delete(session, operation, mapping)
                    elif op_type == "reorder":
                        self._reorder(session, operation, mapping)
                    else:
                        raise DomainError(f"不支持的操作:{op_type}")

    def _create_id_mapping(self, operations: list[dict[str, Any]]) -> dict[str, str]:
        mapping: dict[str, str] = {}
        for operation in operations:
            if isinstance(operation, dict) and operation.get("opType") == "create":
                mapping[str(operation.get("id") or "")] = str(uuid4())
        return mapping

    @staticmethod
    def _real_id(field_id: Any, mapping: dict[str, str]) -> str:
        value = str(field_id or "")
        return mapping.get(value, value)

    @staticmethod
    def _format_options(options: Any, field_type: str) -> list[str]:
        if field_type != "radio" or options is None:
            return []
        if not isinstance(options, list):
            raise DomainError("字段选项无效")
        result = []
        for option in options:
            text = str(option).strip()
            if text and text != "null":
                result.append(text)
        return result

    def _create(self, session: Any, operation: dict[str, Any], mapping: dict[str, str]) -> None:
        name = str(operation.get("name") or "")
        field_type = str(operation.get("type") or "")
        if not 2 <= len(name) <= 10:
            raise DomainError("字段名称必须在2-10个字之间")
        type_label = SUPPORTED_FIELD_TYPES.get(field_type)
        if not type_label:
            raise DomainError(f"不支持的字段类型:{field_type}")
        read_id = self._real_id(operation.get("id"), mapping)
        count = self.repository.count_custom_fields(session)
        field = ArchiveField(
            id=read_id,
            name=name,
            type=field_type,
            type_label=type_label,
            options=self._format_options(operation.get("options", []), field_type),
            used=False,
            hidden=False,
            category=1,
            display_order=count + 1,
            is_delete=False,
            create_time=now(),
            update_time=None,
        )
        self.repository.create(session, field)

    def _update(self, session: Any, operation: dict[str, Any], mapping: dict[str, str]) -> None:
        read_id = self._real_id(operation.get("id"), mapping)
        field = self.repository.get_by_id(session, read_id)
        if field is None:
            raise DomainError("字段不存在或已被删除")
        action = str(operation.get("action") or "")
        if action in ("show", "hide"):
            if read_id in SPECIAL_FIELDS:
                raise DomainError("字段“劝退原因”/“劝退详情”/“退休去向”不允许隐藏")
            field.hidden = action == "hide"
            field.update_time = now()
            self.repository.update(session, field)
            return
        name = str(operation.get("name") or "")
        if name:
            if not 2 <= len(name) <= 10:
                raise DomainError("字段名称必须在2-10个字之间")
            field.name = name
        if field.type == "radio" and "options" in operation:
            field.options = self._format_options(operation.get("options"), "radio")
        field.update_time = now()
        self.repository.update(session, field)

    def _delete(self, session: Any, operation: dict[str, Any], mapping: dict[str, str]) -> None:
        read_id = self._real_id(operation.get("id"), mapping)
        if str(operation.get("id") or "") in SPECIAL_FIELDS:
            raise DomainError("字段“劝退原因”/“劝退详情”/“退休去向”不允许被删除")
        field = self.repository.get_by_id(session, read_id)
        if field is None:
            raise DomainError("字段不存在或已被删除")
        if field.used:
            raise DomainError("该字段已被使用")
        action = str(operation.get("action") or "")
        if action == "delete":
            self.repository.soft_delete(session, read_id)
        elif action == "hide":
            self.repository.hide(session, read_id)
        else:
            raise DomainError(f"无效操作:{action}")

    def _reorder(self, session: Any, operation: dict[str, Any], mapping: dict[str, str]) -> None:
        orders = operation.get("orders") or []
        if not isinstance(orders, list) or not orders:
            raise DomainError("无排序操作")
        resolved: dict[str, int] = {}
        for order in orders:
            read_id = self._real_id(order.get("id"), mapping)
            display_order = int(order.get("displayOrder") or 0)
            if read_id in SPECIAL_FIELDS and display_order != SPECIAL_ORDERS.get(read_id):
                raise DomainError("字段“劝退原因”/“劝退详情”/“退休去向”的顺序不允许被修改")
            resolved[read_id] = display_order
        self.repository.reorder(session, resolved)
