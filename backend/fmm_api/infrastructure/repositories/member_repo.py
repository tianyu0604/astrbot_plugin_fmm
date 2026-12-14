from __future__ import annotations

import json
from typing import Any

from sqlalchemy import MetaData, delete, select, text, update

from ...domain.models import MemberArchive, MemberArchiveHistory, MemberFilter, MemberPage
from ..tables import fm_member, member_archive_history


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8")
    return str(value)


def _optional(value: Any) -> str | None:
    return None if value is None else _text(value)


def _loads(value: Any) -> dict[str, Any]:
    if value is None:
        return {}
    if isinstance(value, (bytes, bytearray)):
        value = value.decode("utf-8")
    if isinstance(value, str):
        if not value.strip():
            return {}
        parsed = json.loads(value)
        return parsed if isinstance(parsed, dict) else {}
    return value if isinstance(value, dict) else {}


class MySQLMemberRepository:
    def __init__(self, member_database: str):
        self.table = fm_member.to_metadata(MetaData(), schema=member_database)

    def _from_row(self, row: Any) -> MemberArchive:
        data = row._mapping if hasattr(row, "_mapping") else row
        return MemberArchive(
            member_id=_text(data["member_id"]),
            member_name=_text(data["member_name"]),
            sex=_text(data["sex"]),
            member_phone=_text(data["member_phone"]),
            member_department=_text(data["member_department"]),
            member_group=_optional(data["member_group"]),
            member_job=_optional(data["member_job"]),
            member_professional_title=_optional(data["member_professional_title"]),
            member_rank=_text(data["member_rank"]),
            member_faculty=_text(data["member_faculty"]),
            member_major=_text(data["member_major"]),
            member_achi=_optional(data["member_achi"]),
            create_time=_text(data["create_time"]),
            stop_time=_optional(data["stop_time"]),
            member_state=_text(data["member_state"]),
            write_user=_text(data["write_user"]),
            info_state=_text(data["info_state"]),
            member_photo=_optional(data["member_photo"]),
            member_email=_text(data["member_email"]),
            code_name=_optional(data["code_name"]),
            qq=_text(data["QQ"]),
            custom_fields=_loads(data["custom_fields"]),
        )

    def _values(self, member: MemberArchive) -> dict[str, Any]:
        return {
            "member_id": member.member_id,
            "member_name": member.member_name,
            "sex": member.sex,
            "member_phone": member.member_phone,
            "member_pwd": member.member_pwd,
            "member_department": member.member_department,
            "member_group": member.member_group,
            "member_job": member.member_job,
            "member_professional_title": member.member_professional_title,
            "member_rank": member.member_rank,
            "member_faculty": member.member_faculty,
            "member_major": member.member_major,
            "member_achi": member.member_achi,
            "create_time": member.create_time,
            "stop_time": member.stop_time,
            "member_state": member.member_state,
            "write_user": member.write_user,
            "info_state": member.info_state,
            "power": member.power,
            "member_photo": member.member_photo,
            "member_email": member.member_email,
            "code_name": member.code_name,
            "QQ": member.qq,
            "custom_fields": json.dumps(member.custom_fields, ensure_ascii=False),
        }

    def missing_names(self, session: Any, names: list[str]) -> list[str]:
        if not names:
            return []
        existing = {
            _text(row[0])
            for row in session.execute(
                select(self.table.c.member_name).where(self.table.c.member_name.in_(names))
            ).all()
        }
        return [name for name in names if name not in existing]

    def batch_create(self, session: Any, members: list[MemberArchive]) -> None:
        if members:
            session.execute(self.table.insert(), [self._values(member) for member in members])

    def page(self, session: Any, filter: MemberFilter, page: int, page_size: int) -> MemberPage:
        page = max(1, page)
        page_size = 15 if page_size < 1 else min(page_size, 100)
        conditions = []
        params: dict[str, Any] = {}
        if filter.keyword:
            conditions.append("(member_name LIKE :keyword OR code_name LIKE :keyword)")
            params["keyword"] = f"%{filter.keyword}%"
        if filter.sex:
            conditions.append("sex = :sex")
            params["sex"] = filter.sex
        if filter.member_state:
            conditions.append("member_state = :member_state")
            params["member_state"] = filter.member_state
        where = (" WHERE " + " AND ".join(conditions)) if conditions else ""
        table_name = f"`{self.table.schema}`.`{self.table.name}`"
        total = int(
            session.execute(
                text(f"SELECT COUNT(*) FROM {table_name}" + where), params
            ).scalar_one()
        )
        total_pages = total // page_size + (1 if total % page_size else 0)
        result = MemberPage([], page, page_size, total, total_pages)
        if total == 0 or page > total_pages:
            return result
        rows = session.execute(
            text(
                f"SELECT * FROM {table_name}"
                + where
                + " ORDER BY member_id ASC LIMIT :limit OFFSET :offset"
            ),
            {**params, "limit": page_size, "offset": (page - 1) * page_size},
        ).all()
        result.members = [self._from_row(row) for row in rows]
        return result

    def get_by_id(self, session: Any, member_id: str, lock: bool = False) -> MemberArchive | None:
        statement = select(self.table).where(self.table.c.member_id == member_id)
        if lock:
            statement = statement.with_for_update()
        row = session.execute(statement).first()
        return self._from_row(row) if row else None

    def update(self, session: Any, member: MemberArchive) -> None:
        values = {
            key: value
            for key, value in self._values(member).items()
            if key not in ("member_pwd", "power", "member_id")
        }
        session.execute(
            update(self.table).where(self.table.c.member_id == member.member_id).values(**values)
        )

    def delete(self, session: Any, member_id: str) -> bool:
        result = session.execute(delete(self.table).where(self.table.c.member_id == member_id))
        return result.rowcount == 1

    def history(self, session: Any, member_id: str) -> list[MemberArchiveHistory]:
        rows = session.execute(
            select(member_archive_history)
            .where(member_archive_history.c.member_id == member_id)
            .order_by(member_archive_history.c.update_time.desc())
        ).all()
        result = []
        for row in rows:
            data = row._mapping
            result.append(
                MemberArchiveHistory(
                    id=_text(data["id"]),
                    member_id=_text(data["member_id"]),
                    reason=_text(data["reason"]),
                    before_date=_loads(data["before_date"]),
                    after_date=_loads(data["after_date"]),
                    update_time=data["update_time"],
                )
            )
        return result

    def add_history(self, session: Any, history: MemberArchiveHistory) -> None:
        session.execute(
            member_archive_history.insert().values(
                id=history.id,
                member_id=history.member_id,
                reason=history.reason,
                before_date=json.dumps(history.before_date, ensure_ascii=False),
                after_date=json.dumps(history.after_date, ensure_ascii=False),
                update_time=history.update_time,
            )
        )
