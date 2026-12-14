from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select, update

from ...common.time import now
from ...domain.models import ArchiveField
from ..tables import archive_field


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


class MySQLArchiveFieldRepository:
    def _from_row(self, row: Any) -> ArchiveField:
        data = row._mapping if hasattr(row, "_mapping") else row
        return ArchiveField(
            id=str(data["id"]),
            name=str(data["name"] or ""),
            type=str(data["type"] or ""),
            type_label=str(data["type_label"] or ""),
            options=list(_loads(data["options"], []) or []),
            used=bool(data["used"]),
            hidden=bool(data["hidden"]),
            category=int(data["category"]),
            display_order=int(data["display_order"]),
            is_delete=bool(data["is_delete"]),
            create_time=data["create_time"],
            update_time=data["update_time"],
        )

    def list_fields(self, session: Any, include_deleted: bool = False) -> list[ArchiveField]:
        statement = select(archive_field).order_by(archive_field.c.display_order.asc())
        if not include_deleted:
            statement = statement.where(archive_field.c.is_delete.is_(False))
        return [self._from_row(row) for row in session.execute(statement).all()]

    def get_by_id(self, session: Any, field_id: str) -> ArchiveField | None:
        row = session.execute(
            select(archive_field).where(
                archive_field.c.id == field_id, archive_field.c.is_delete.is_(False)
            )
        ).first()
        return self._from_row(row) if row else None

    def count_custom_fields(self, session: Any) -> int:
        from sqlalchemy import func

        return int(
            session.execute(
                select(func.count()).select_from(archive_field).where(
                    archive_field.c.category == 1, archive_field.c.is_delete.is_(False)
                )
            ).scalar_one()
        )

    def create(self, session: Any, field: ArchiveField) -> None:
        session.execute(
            archive_field.insert().values(
                id=field.id,
                name=field.name,
                type=field.type,
                type_label=field.type_label,
                options=_dumps(field.options),
                used=field.used,
                hidden=field.hidden,
                category=field.category,
                display_order=field.display_order,
                is_delete=field.is_delete,
                create_time=field.create_time,
                update_time=field.update_time,
            )
        )

    def update(self, session: Any, field: ArchiveField) -> None:
        session.execute(
            update(archive_field)
            .where(archive_field.c.id == field.id)
            .values(
                name=field.name,
                type=field.type,
                type_label=field.type_label,
                options=_dumps(field.options),
                used=field.used,
                hidden=field.hidden,
                category=field.category,
                display_order=field.display_order,
                is_delete=field.is_delete,
                update_time=field.update_time,
            )
        )

    def hide(self, session: Any, field_id: str) -> None:
        session.execute(
            update(archive_field)
            .where(archive_field.c.id == field_id)
            .values(hidden=True, update_time=now())
        )

    def soft_delete(self, session: Any, field_id: str) -> None:
        session.execute(
            update(archive_field)
            .where(archive_field.c.id == field_id)
            .values(is_delete=True, update_time=now())
        )

    def reorder(self, session: Any, orders: dict[str, int]) -> None:
        stamp = now()
        for field_id, display_order in orders.items():
            session.execute(
                update(archive_field)
                .where(archive_field.c.id == field_id)
                .values(display_order=display_order, update_time=stamp)
            )

    def mark_used(self, session: Any, field_ids: list[str]) -> None:
        unique_ids = list(dict.fromkeys(item for item in field_ids if item))
        if not unique_ids:
            return
        session.execute(
            update(archive_field)
            .where(archive_field.c.id.in_(unique_ids), archive_field.c.used.is_(False))
            .values(used=True, update_time=now())
        )

    def radio_options(self, session: Any) -> list[ArchiveField]:
        rows = session.execute(
            select(archive_field)
            .where(
                archive_field.c.type == "radio",
                archive_field.c.used.is_(True),
                archive_field.c.hidden.is_(False),
                archive_field.c.is_delete.is_(False),
            )
            .order_by(archive_field.c.display_order.asc(), archive_field.c.id.asc())
        ).all()
        return [self._from_row(row) for row in rows]
