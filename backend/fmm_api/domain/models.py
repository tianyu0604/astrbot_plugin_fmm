from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from .constants import MEMBER_JSON_KEYS


@dataclass
class ArchiveField:
    id: str
    name: str
    type: str
    type_label: str
    options: list[str] = field(default_factory=list)
    used: bool = False
    hidden: bool = False
    category: int = 1
    display_order: int = 0
    is_delete: bool = False
    create_time: datetime | None = None
    update_time: datetime | None = None

    @property
    def description(self) -> str:
        if not self.options:
            return self.type_label
        return self.type_label + "-选项:" + ",".join(self.options)

    def to_payload(self, operable: bool = True) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "typeLabel": self.type_label,
            "description": self.description,
            "options": list(self.options),
            "hidden": self.hidden,
            "displayOrder": self.display_order,
            "isDeleted": self.is_delete,
            "used": self.used,
            "isOperable": operable,
        }


@dataclass
class MemberArchive:
    member_id: str = ""
    member_name: str = ""
    sex: str = ""
    member_phone: str = ""
    member_pwd: str | None = None
    member_department: str = ""
    member_group: str | None = None
    member_job: str | None = None
    member_professional_title: str | None = None
    member_rank: str = ""
    member_faculty: str = ""
    member_major: str = ""
    member_achi: str | None = None
    create_time: str = ""
    stop_time: str | None = None
    member_state: str = ""
    write_user: str = ""
    info_state: str = ""
    power: str | None = None
    member_photo: str | None = None
    member_email: str = ""
    code_name: str | None = None
    qq: str = ""
    custom_fields: dict[str, Any] = field(default_factory=dict)

    def to_payload(self) -> dict[str, Any]:
        values: dict[str, Any] = {
            "memberId": self.member_id,
            "memberName": self.member_name,
            "sex": self.sex,
            "memberPhone": self.member_phone,
            "memberDepartment": self.member_department,
            "memberGroup": self.member_group,
            "memberJob": self.member_job,
            "memberProfessionalTitle": self.member_professional_title,
            "memberRank": self.member_rank,
            "memberFaculty": self.member_faculty,
            "memberMajor": self.member_major,
            "memberAchi": self.member_achi,
            "createTime": self.create_time,
            "stopTime": self.stop_time,
            "memberState": self.member_state,
            "writeUser": self.write_user,
            "infoState": self.info_state,
            "memberPhoto": self.member_photo,
            "memberEmail": self.member_email,
            "codeName": self.code_name,
            "QQ": self.qq,
            "customFields": dict(self.custom_fields),
        }
        return {key: values[key] for key in MEMBER_JSON_KEYS + ("customFields",)}

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> "MemberArchive":
        def text(key: str) -> str:
            value = payload.get(key)
            return "" if value is None else str(value)

        def optional(key: str) -> str | None:
            value = payload.get(key)
            return None if value is None else str(value)

        custom = payload.get("customFields")
        return cls(
            member_id=text("memberId"),
            member_name=text("memberName"),
            sex=text("sex"),
            member_phone=text("memberPhone"),
            member_department=text("memberDepartment"),
            member_group=optional("memberGroup"),
            member_job=optional("memberJob"),
            member_professional_title=optional("memberProfessionalTitle"),
            member_rank=text("memberRank"),
            member_faculty=text("memberFaculty"),
            member_major=text("memberMajor"),
            member_achi=optional("memberAchi"),
            create_time=text("createTime"),
            stop_time=optional("stopTime"),
            member_state=text("memberState"),
            write_user=text("writeUser"),
            info_state=text("infoState"),
            member_photo=optional("memberPhoto"),
            member_email=text("memberEmail"),
            code_name=optional("codeName"),
            qq=text("QQ"),
            custom_fields=dict(custom) if isinstance(custom, dict) else {},
        )


@dataclass
class MemberArchiveHistory:
    id: str
    member_id: str
    reason: str
    before_date: dict[str, Any]
    after_date: dict[str, Any]
    update_time: datetime


@dataclass
class MemberFilter:
    keyword: str = ""
    sex: str = ""
    member_state: str = ""


@dataclass
class MemberPage:
    members: list[MemberArchive]
    page: int
    page_size: int
    total: int
    total_pages: int


@dataclass
class ParseError:
    index: int
    message: str

    def to_payload(self) -> dict[str, Any]:
        return {"index": self.index, "message": self.message}


@dataclass
class BatchCreateResult:
    success_count: int = 0
    duplicated: list[str] = field(default_factory=list)
    parse_errors: list[ParseError] = field(default_factory=list)

    def to_payload(self) -> dict[str, Any]:
        return {
            "successCount": self.success_count,
            "duplicateCount": list(self.duplicated),
            "paraseErrors": [item.to_payload() for item in self.parse_errors],
        }


@dataclass
class ExportHistory:
    id: str
    title: str
    filter: dict[str, Any]
    selected_fields: list[str]
    sort_rules: list[dict[str, str]]
    create_time: datetime
    is_deleted: bool = False
    deleted_time: datetime | None = None


@dataclass
class ExportPreviewRequest:
    filter: dict[str, Any] = field(default_factory=dict)
    selected_fields: list[str] = field(default_factory=list)
    sort_rules: list[dict[str, str]] = field(default_factory=list)


@dataclass
class ExportRequest:
    title: str
    filter: dict[str, Any]
    selected_fields: list[str]
    sort_rules: list[dict[str, str]]


@dataclass
class UsedOptions:
    id: str
    name: str
    options: list[str]

    def to_payload(self) -> dict[str, Any]:
        return {"id": self.id, "name": self.name, "options": list(self.options)}
