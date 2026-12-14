from __future__ import annotations

from fmm_api.domain.constants import DEFAULT_EXPORT_FIELDS
from fmm_api.domain.models import ExportPreviewRequest, ExportRequest

from fakes import build_services


def test_preview_uses_default_fields_and_exports(tmp_path):
    _config, services, repos = build_services(tmp_path)
    service = services["export"]
    result = service.get_preview(ExportPreviewRequest())
    assert result["total"] == 1
    assert repos["export_repo"].last_request.selected_fields == list(DEFAULT_EXPORT_FIELDS)


def test_export_history_save_list_detail_delete(tmp_path):
    _config, services, repos = build_services(tmp_path)
    service = services["export"]
    service.save_preview(
        ExportRequest(
            title="团队名单",
            filter={"customFields": {}},
            selected_fields=list(DEFAULT_EXPORT_FIELDS),
            sort_rules=[],
        )
    )
    history = repos["export_repo"].histories[0]
    assert history.title == "团队名单"

    listed = service.get_history_list()
    assert listed[0]["fieldCount"] == 2
    detail = service.get_history(history.id)
    assert detail["title"] == "团队名单"
    assert detail["exportPreview"]["total"] == 1

    service.delete_history(history.id)
    assert repos["export_repo"].histories[0].is_deleted is True
    assert service.get_history_list() == []
