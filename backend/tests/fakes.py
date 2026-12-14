from __future__ import annotations

from dataclasses import replace
from typing import Any

from fmm_api.application.archive_field_service import ArchiveFieldService
from fmm_api.application.export_roster_service import ExportRosterService
from fmm_api.application.member_service import MemberService
from fmm_api.config import AuthConfig, Config, load_config
from fmm_api.domain.models import ArchiveField, MemberArchive, MemberArchiveHistory, MemberPage


class FakeSession:
    def __enter__(self) -> "FakeSession":
        return self

    def __exit__(self, *_args: Any) -> bool:
        return False

    def begin(self) -> "FakeSession":
        return self


class FakeArchiveRepository:
    def __init__(self, fields: list[ArchiveField] | None = None):
        self.fields = list(fields or [])

    def list_fields(self, _session: Any, include_deleted: bool = False) -> list[ArchiveField]:
        rows = self.fields if include_deleted else [f for f in self.fields if not f.is_delete]
        return sorted(rows, key=lambda f: f.display_order)

    def get_by_id(self, _session: Any, field_id: str) -> ArchiveField | None:
        return next((f for f in self.fields if f.id == field_id and not f.is_delete), None)

    def count_custom_fields(self, _session: Any) -> int:
        return len([f for f in self.fields if f.category == 1 and not f.is_delete])

    def create(self, _session: Any, field: ArchiveField) -> None:
        self.fields.append(field)

    def update(self, _session: Any, field: ArchiveField) -> None:
        self.fields = [field if item.id == field.id else item for item in self.fields]

    def hide(self, _session: Any, field_id: str) -> None:
        for field in self.fields:
            if field.id == field_id:
                field.hidden = True

    def soft_delete(self, _session: Any, field_id: str) -> None:
        for field in self.fields:
            if field.id == field_id:
                field.is_delete = True

    def reorder(self, _session: Any, orders: dict[str, int]) -> None:
        for field in self.fields:
            if field.id in orders:
                field.display_order = orders[field.id]

    def mark_used(self, _session: Any, field_ids: list[str]) -> None:
        for field in self.fields:
            if field.id in field_ids:
                field.used = True

    def radio_options(self, _session: Any) -> list[ArchiveField]:
        return [
            field
            for field in self.list_fields(_session)
            if field.type == "radio" and field.used and not field.hidden
        ]


class FakeMemberRepository:
    def __init__(self):
        self.members: list[MemberArchive] = []
        self.history_rows: list[MemberArchiveHistory] = []

    def missing_names(self, _session: Any, names: list[str]) -> list[str]:
        existing = {member.member_name for member in self.members}
        return [name for name in names if name not in existing]

    def batch_create(self, _session: Any, members: list[MemberArchive]) -> None:
        self.members.extend(members)

    def page(self, _session: Any, filter: Any, page: int, page_size: int) -> MemberPage:
        rows = list(self.members)
        if filter.keyword:
            rows = [
                member
                for member in rows
                if filter.keyword in member.member_name or filter.keyword in (member.code_name or "")
            ]
        if filter.sex:
            rows = [member for member in rows if member.sex == filter.sex]
        if filter.member_state:
            rows = [member for member in rows if member.member_state == filter.member_state]
        total = len(rows)
        total_pages = total // page_size + (1 if total % page_size else 0)
        start = (page - 1) * page_size
        return MemberPage(rows[start : start + page_size], page, page_size, total, total_pages)

    def get_by_id(self, _session: Any, member_id: str, lock: bool = False) -> MemberArchive | None:
        return next((member for member in self.members if member.member_id == member_id), None)

    def update(self, _session: Any, member: MemberArchive) -> None:
        self.members = [member if item.member_id == member.member_id else item for item in self.members]

    def delete(self, _session: Any, member_id: str) -> bool:
        before = len(self.members)
        self.members = [member for member in self.members if member.member_id != member_id]
        return len(self.members) != before

    def history(self, _session: Any, member_id: str) -> list[MemberArchiveHistory]:
        return [row for row in self.history_rows if row.member_id == member_id]

    def add_history(self, _session: Any, history: MemberArchiveHistory) -> None:
        self.history_rows.append(history)


class FakeExportRepository:
    def __init__(self):
        self.histories = []
        self.last_request = None

    def validate_field_ids(self, _session: Any, request: Any) -> None:
        self.last_request = request

    def preview(self, _session: Any, request: Any) -> tuple[list[dict[str, Any]], int]:
        self.last_request = request
        return [{"13dacc46-10c6-40e3-8734-6a43fea7bbfc": "M0000001"}], 1

    def save_history(self, _session: Any, history: Any) -> None:
        self.histories.append(history)

    def list_histories(self, _session: Any) -> list[Any]:
        return [history for history in self.histories if not history.is_deleted]

    def get_history(self, _session: Any, history_id: str) -> Any | None:
        return next((history for history in self.histories if history.id == history_id and not history.is_deleted), None)

    def delete_history(self, _session: Any, history_id: str) -> None:
        for history in self.histories:
            if history.id == history_id:
                history.is_deleted = True


def build_services(tmp_path):
    archive_repo = FakeArchiveRepository()
    member_repo = FakeMemberRepository()
    export_repo = FakeExportRepository()
    session_factory = FakeSession
    archive = ArchiveFieldService(archive_repo, session_factory)
    member = MemberService(member_repo, archive_repo, session_factory)
    export = ExportRosterService(export_repo, member, session_factory)
    config: Config = replace(
        load_config("dev"),
        auth=AuthConfig(
            web_password="test-password-12345",
            password_file=tmp_path / "admin_password.txt",
        ),
    )
    return config, {"archive": archive, "member": member, "export": export}, {
        "archive_repo": archive_repo,
        "member_repo": member_repo,
        "export_repo": export_repo,
    }


def member_payload(**overrides: Any) -> dict[str, Any]:
    payload = {
        "memberId": "M0000001",
        "memberName": "张三",
        "sex": "男",
        "memberPhone": "13800000000",
        "memberDepartment": "运营部",
        "memberGroup": None,
        "memberJob": None,
        "memberProfessionalTitle": None,
        "memberRank": "干事",
        "memberFaculty": "数管学院",
        "memberMajor": "数据管理",
        "memberAchi": None,
        "createTime": "2025-01-01",
        "stopTime": None,
        "memberState": "在职",
        "writeUser": "admin",
        "infoState": "在线",
        "memberPhoto": None,
        "memberEmail": "a@example.com",
        "codeName": None,
        "QQ": "12345",
        "customFields": {},
    }
    payload.update(overrides)
    return payload
