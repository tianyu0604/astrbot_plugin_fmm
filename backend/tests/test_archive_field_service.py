from __future__ import annotations

import pytest

from fmm_api.domain.errors import DomainError
from fmm_api.domain.models import ArchiveField

from fakes import build_services


def test_archive_field_create_update_reorder_and_delete(tmp_path):
    _config, services, repos = build_services(tmp_path)
    service = services["archive"]
    repo = repos["archive_repo"]

    service.save_changes(
        [{"opType": "create", "id": "temp-1", "name": "部门", "type": "text"}]
    )
    field = repo.fields[0]
    assert field.id != "temp-1"
    assert field.name == "部门"
    assert field.type_label == "自由文本"
    assert field.display_order == 1

    service.save_changes([{"opType": "update", "id": field.id, "name": "所属部门"}])
    assert repo.fields[0].name == "所属部门"

    service.save_changes([{"opType": "update", "id": field.id, "action": "hide"}])
    assert repo.fields[0].hidden is True
    service.save_changes([{"opType": "update", "id": field.id, "action": "show"}])
    assert repo.fields[0].hidden is False

    service.save_changes(
        [{"opType": "reorder", "orders": [{"id": field.id, "displayOrder": 5}]}]
    )
    assert repo.fields[0].display_order == 5

    service.save_changes([{"opType": "delete", "id": field.id, "action": "delete"}])
    assert repo.fields[0].is_delete is True


def test_used_field_delete_becomes_hidden(tmp_path):
    _config, services, repos = build_services(tmp_path)
    repo = repos["archive_repo"]
    repo.fields.append(
        ArchiveField(
            id="11111111-1111-1111-1111-111111111111",
            name="职责",
            type="text",
            type_label="自由文本",
            used=True,
            category=1,
            display_order=2,
        )
    )
    with pytest.raises(DomainError, match="已被使用"):
        services["archive"].save_changes(
            [{"opType": "delete", "id": repo.fields[0].id, "action": "delete"}]
        )
    with pytest.raises(DomainError, match="已被使用"):
        services["archive"].save_changes(
            [{"opType": "delete", "id": repo.fields[0].id, "action": "hide"}]
        )
    repo.fields[0].used = False
    services["archive"].save_changes(
        [{"opType": "delete", "id": repo.fields[0].id, "action": "hide"}]
    )
    assert repo.fields[0].hidden is True


def test_special_fields_cannot_hide_delete_or_reorder(tmp_path):
    _config, services, repos = build_services(tmp_path)
    special = "5cfce2fa-552f-4759-8f87-56b207637a22"
    repos["archive_repo"].fields.append(
        ArchiveField(
            id=special,
            name="劝退原因",
            type="text",
            type_label="自由文本",
            category=0,
            display_order=1,
        )
    )
    service = services["archive"]
    with pytest.raises(DomainError):
        service.save_changes([{"opType": "update", "id": special, "action": "hide"}])
    with pytest.raises(DomainError):
        service.save_changes([{"opType": "delete", "id": special, "action": "delete"}])
    with pytest.raises(DomainError):
        service.save_changes(
            [{"opType": "reorder", "orders": [{"id": special, "displayOrder": 9}]}]
        )
