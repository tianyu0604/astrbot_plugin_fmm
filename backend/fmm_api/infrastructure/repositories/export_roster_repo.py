from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy import select, text, update

from ...common.time import now
from ...domain.constants import SYSTEM_FIELD_COLUMNS
from ...domain.models import ExportHistory, ExportPreviewRequest
from ..tables import archive_field, export_history


def _loads(value: Any, fallback: Any) -> Any:
    if value is None:
        return fallback
    if isinstance(value, (bytes, bytearray)):
        value = value.decode("utf-8")
    if isinstance(value, str):
        if not value.strip():
            return fallback
        return json.loads(value)
    return value


def _dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8")
    return str(value)


class MySQLExportRosterRepository:
    def __init__(self, database: Any):
        self.database = database

    def validate_field_ids(self, session: Any, request: ExportPreviewRequest) -> None:
        ids: set[str] = set(request.selected_fields)
        custom = (request.filter or {}).get("customFields") or {}
        if isinstance(custom, dict):
            ids.update(str(key) for key in custom)
        for rule in request.sort_rules or []:
            field_id = str((rule or {}).get("field") or "")
            ids.add(field_id)
            order = str((rule or {}).get("order") or "").upper()
            if order not in ("ASC", "DESC"):
                raise ValueError(f"不支持的排序方向: {(rule or {}).get('order')}")
        if not ids:
            return
        values = []
        for field_id in ids:
            try:
                uuid.UUID(field_id)
            except (ValueError, AttributeError) as exc:
                raise ValueError(f"无效的字段ID: {field_id}") from exc
            values.append(field_id)
        rows = session.execute(
            select(archive_field.c.id, archive_field.c.category).where(
                archive_field.c.id.in_(values), archive_field.c.is_delete.is_(False)
            )
        ).all()
        for row in rows:
            field_id = _text(row[0])
            category = int(row[1])
            fixed_column = field_id in SYSTEM_FIELD_COLUMNS
            if category == 0:
                if (
                    not fixed_column
                    and field_id != "5cfce2fa-552f-4759-8f87-56b207637a22"
                    and field_id != "23dacc46-10c6-40e3-8734-6a43fea7bbfc"
                ):
                    raise ValueError(f"系统字段未配置来源映射: {field_id}")
            elif category == 1:
                if fixed_column:
                    raise ValueError(f"自定义字段与系统字段映射冲突: {field_id}")
            else:
                raise ValueError(f"字段分类无效: {field_id}")
            ids.discard(field_id)
        if ids:
            raise ValueError(f"导出字段不存在或已删除: {sorted(ids)[0]}")

    def _where(self, request: ExportPreviewRequest) -> tuple[str, dict[str, Any]]:
        clauses: list[str] = []
        params: dict[str, Any] = {}
        custom = (request.filter or {}).get("customFields") or {}
        if not isinstance(custom, dict):
            raise ValueError("筛选条件格式错误")
        for index, (field_id, values) in enumerate(custom.items()):
            if not isinstance(values, list) or not values:
                continue
            key = f"v{index}"
            if field_id in SYSTEM_FIELD_COLUMNS:
                column = SYSTEM_FIELD_COLUMNS[field_id]
                clauses.append(f"ma.`{column}` IN :{key}")
                params[key] = values
            else:
                clauses.append(
                    f"JSON_UNQUOTE(JSON_EXTRACT(ma.custom_fields, :{key}_path)) IN :{key}"
                )
                params[f"{key}_path"] = "$." + json.dumps(field_id)
                params[key] = values
        return ((" WHERE " + " AND ".join(clauses)) if clauses else ""), params

    def _order(self, request: ExportPreviewRequest) -> tuple[str, dict[str, Any]]:
        orders: list[str] = []
        params: dict[str, Any] = {}
        for index, rule in enumerate(request.sort_rules or []):
            field_id = str(rule.get("field") or "")
            order = "DESC" if str(rule.get("order") or "").upper() == "DESC" else "ASC"
            if field_id in SYSTEM_FIELD_COLUMNS:
                column = SYSTEM_FIELD_COLUMNS[field_id]
                if column == "member_name":
                    orders.append(f"CONVERT(ma.member_name USING gbk) {order}")
                else:
                    orders.append(f"ma.`{column}` {order}")
            else:
                key = f"s{index}"
                params[f"{key}_path"] = "$." + json.dumps(field_id)
                orders.append(
                    f"(JSON_EXTRACT(ma.custom_fields, :{key}_path) IS NULL) {order}, "
                    f"JSON_UNQUOTE(JSON_EXTRACT(ma.custom_fields, :{key}_path)) {order}"
                )
        orders.append("ma.member_id ASC")
        return ", ".join(orders), params

    def preview(self, session: Any, request: ExportPreviewRequest) -> tuple[list[dict[str, Any]], int]:
        self.validate_field_ids(session, request)
        selected = list(request.selected_fields or []) or [
            "27ea0d2b-34fa-437a-a8fc-d97a8096f3e9",
            "13dacc46-10c6-40e3-8734-6a43fea7bbfc",
        ]
        where, params = self._where(request)
        order, order_params = self._order(request)
        params.update(order_params)
        with self.database.member_session() as member_session:
            total = int(
                member_session.execute(
                    text("SELECT COUNT(*) FROM fm_member AS ma" + where), params
                ).scalar_one()
            )
            if total == 0:
                return [], 0
            select_fields = ["ma.member_id", "ma.custom_fields"]
            seen = {"member_id"}
            for field_id in selected:
                column = SYSTEM_FIELD_COLUMNS.get(field_id)
                if column and column not in seen:
                    select_fields.append(f"ma.`{column}`")
                    seen.add(column)
            rows = member_session.execute(
                text(
                    "SELECT "
                    + ", ".join(select_fields)
                    + " FROM fm_member AS ma"
                    + where
                    + " ORDER BY "
                    + order
                ),
                params,
            ).all()
        result: list[dict[str, Any]] = []
        for row in rows:
            data = row._mapping
            custom_fields = _loads(data.get("custom_fields"), {})
            output: dict[str, Any] = {}
            for field_id in selected:
                column = SYSTEM_FIELD_COLUMNS.get(field_id)
                if column:
                    output[field_id] = _text(data.get(column))
                else:
                    output[field_id] = custom_fields.get(field_id)
            output["13dacc46-10c6-40e3-8734-6a43fea7bbfc"] = _text(data.get("member_id"))
            result.append(output)
        return result, total

    def save_history(self, session: Any, history: ExportHistory) -> None:
        session.execute(
            export_history.insert().values(
                id=history.id,
                title=history.title,
                filter=_dumps(history.filter),
                selected_fields=_dumps(history.selected_fields),
                sort_rules=_dumps(history.sort_rules),
                create_time=history.create_time,
                is_deleted=history.is_deleted,
                deleted_time=history.deleted_time,
            )
        )

    def _history_from_row(self, row: Any) -> ExportHistory:
        data = row._mapping if hasattr(row, "_mapping") else row
        return ExportHistory(
            id=_text(data["id"]),
            title=_text(data["title"]),
            filter=_loads(data["filter"], {}),
            selected_fields=list(_loads(data["selected_fields"], []) or []),
            sort_rules=list(_loads(data["sort_rules"], []) or []),
            create_time=data["create_time"],
            is_deleted=bool(data["is_deleted"]),
            deleted_time=data["deleted_time"],
        )

    def list_histories(self, session: Any) -> list[ExportHistory]:
        rows = session.execute(
            select(export_history)
            .where(export_history.c.is_deleted.is_(False))
            .order_by(export_history.c.create_time.desc())
        ).all()
        return [self._history_from_row(row) for row in rows]

    def get_history(self, session: Any, history_id: str) -> ExportHistory | None:
        row = session.execute(
            select(export_history).where(
                export_history.c.id == history_id, export_history.c.is_deleted.is_(False)
            )
        ).first()
        return self._history_from_row(row) if row else None

    def delete_history(self, session: Any, history_id: str) -> None:
        session.execute(
            update(export_history)
            .where(export_history.c.id == history_id, export_history.c.is_deleted.is_(False))
            .values(is_deleted=True, deleted_time=now())
        )
