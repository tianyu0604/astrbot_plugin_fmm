from __future__ import annotations

from typing import Any
from uuid import uuid4

from ..common.time import now
from ..domain.constants import DEFAULT_EXPORT_FIELDS
from ..domain.errors import DomainError
from ..domain.models import ExportHistory, ExportPreviewRequest, ExportRequest


class ExportRosterService:
    def __init__(self, repository: Any, member_service: Any, session_factory: Any):
        self.repository = repository
        self.member_service = member_service
        self.session_factory = session_factory

    def get_preview(self, request: ExportPreviewRequest) -> dict[str, Any]:
        if not request.selected_fields:
            request.selected_fields = list(DEFAULT_EXPORT_FIELDS)
        with self.session_factory() as session:
            try:
                members, total = self.repository.preview(session, request)
            except ValueError as exc:
                raise DomainError(str(exc)) from exc
        return {"members": members, "total": total}

    def save_preview(self, request: ExportRequest) -> None:
        history = ExportHistory(
            id=str(uuid4()),
            title=request.title,
            filter=request.filter,
            selected_fields=request.selected_fields,
            sort_rules=request.sort_rules,
            create_time=now(),
            is_deleted=False,
            deleted_time=None,
        )
        with self.session_factory() as session:
            with session.begin():
                self.repository.save_history(session, history)

    def get_history(self, history_id: str) -> dict[str, Any]:
        with self.session_factory() as session:
            history = self.repository.get_history(session, history_id)
            if history is None:
                raise DomainError("获取导出记录失败")
            preview_request = ExportPreviewRequest(
                selected_fields=history.selected_fields,
                sort_rules=history.sort_rules,
                filter=history.filter,
            )
            try:
                members, total = self.repository.preview(session, preview_request)
            except ValueError as exc:
                raise DomainError(str(exc)) from exc
        return {
            "id": history.id,
            "title": history.title,
            "filter": history.filter,
            "selectedFields": history.selected_fields,
            "sortRules": history.sort_rules,
            "createTime": self._slash_time(history.create_time),
            "isDeleted": history.is_deleted,
            "deletedTime": history.deleted_time.isoformat() if history.deleted_time else None,
            "exportPreview": {"members": members, "total": total},
        }

    def delete_history(self, history_id: str) -> None:
        with self.session_factory() as session:
            with session.begin():
                self.repository.delete_history(session, history_id)

    def get_history_list(self) -> list[dict[str, Any]]:
        with self.session_factory() as session:
            histories = self.repository.list_histories(session)
            result = []
            for history in histories:
                record = self.repository.get_history(session, history.id)
                if record is None:
                    raise DomainError("查询导出成员记录失败")
                result.append(
                    {
                        "id": history.id,
                        "title": history.title,
                        "createTime": self._slash_time(history.create_time),
                        "fieldCount": len(record.selected_fields),
                        "ruleCount": len(record.sort_rules),
                    }
                )
        return result

    def get_used_options(self) -> list[dict[str, Any]]:
        return [item.to_payload() for item in self.member_service.radio_options()]

    @staticmethod
    def _slash_time(value: Any) -> str:
        if value is None:
            return ""
        return f"{value.year}/{value.month:02d}/{value.day:02d} {value:%H:%M:%S}"
