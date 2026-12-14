from __future__ import annotations

from datetime import datetime

import pytest

from fmm_api.domain.errors import DomainError
from fmm_api.domain.models import ArchiveField, MemberArchiveHistory, MemberFilter

from fakes import build_services, member_payload


def test_batch_create_and_duplicate_name(tmp_path):
    _config, services, repos = build_services(tmp_path)
    service = services["member"]
    result = service.batch_create([member_payload()])
    assert result.success_count == 1
    assert repos["member_repo"].members[0].member_name == "张三"

    duplicate = service.batch_create([member_payload(memberId="M0000002", QQ="54321")])
    assert duplicate.success_count == 0
    assert duplicate.duplicated == ["张三"]


def test_batch_validation_reports_errors(tmp_path):
    _config, services, _repos = build_services(tmp_path)
    result = services["member"].batch_create(
        [member_payload(memberName="", QQ="", memberPhone="")]
    )
    assert result.success_count == 0
    messages = [item.message for item in result.parse_errors]
    assert "memberName不能为空" in messages
    assert "memberPhone不能为空" in messages


def test_update_member_writes_history(tmp_path):
    _config, services, repos = build_services(tmp_path)
    service = services["member"]
    service.batch_create([member_payload()])
    member_id = repos["member_repo"].members[0].member_id

    service.update_member(member_id, {"memberName": "李四"}, "改名")
    assert repos["member_repo"].members[0].member_name == "李四"
    record = repos["member_repo"].history_rows[0]
    assert record.before_date["memberName"] == "张三"
    assert record.after_date["memberName"] == "李四"

    history = service.get_history(member_id)
    assert history[0]["beforeDate"]["memberName"] == "张三"
    assert history[0]["afterDate"]["memberName"] == "李四"


def test_update_allows_legacy_empty_required_fields(tmp_path):
    _config, services, repos = build_services(tmp_path)
    service = services["member"]
    service.batch_create([member_payload()])
    member = repos["member_repo"].members[0]
    # 模拟历史数据缺少 QQ / 邮箱
    member.qq = ""
    member.member_email = ""

    service.update_member(member.member_id, {"memberName": "李四"}, "改名")
    current = repos["member_repo"].members[0]
    assert current.member_name == "李四"

    # 原本有值的必填项仍然不允许被清空
    current.qq = "12345"
    with pytest.raises(DomainError, match="QQ不能为空"):
        service.update_member(member.member_id, {"QQ": ""}, "清空QQ")


def test_member_list_filters_and_status_custom_fields(tmp_path):
    _config, services, repos = build_services(tmp_path)
    field_id = "11111111-1111-1111-1111-111111111111"
    repos["archive_repo"].fields.append(
        ArchiveField(
            id=field_id,
            name="职责",
            type="text",
            type_label="自由文本",
            category=1,
            display_order=1,
        )
    )
    special = "5cfce2fa-552f-4759-8f87-56b207637a22"
    services["member"].batch_create(
        [member_payload(customFields={field_id: "运营", special: "不应展示"})]
    )
    result = services["member"].list_members(
        MemberFilter(keyword="张", sex="男", member_state="在职"),
        1,
        20,
    )
    assert result["total"] == 1
    assert result["members"][0]["customFields"] == {field_id: "运营"}


def test_history_custom_field_names_are_converted(tmp_path):
    _config, services, repos = build_services(tmp_path)
    field_id = "11111111-1111-1111-1111-111111111111"
    repos["archive_repo"].fields.append(
        ArchiveField(
            id=field_id,
            name="职责",
            type="text",
            type_label="自由文本",
            category=1,
            display_order=1,
        )
    )
    repos["member_repo"].history_rows.append(
        MemberArchiveHistory(
            id="history-1",
            member_id="M0000001",
            reason="调整",
            before_date={"customFields": {field_id: "旧"}},
            after_date={"customFields": {field_id: "新"}},
            update_time=datetime(2025, 1, 2, 3, 4, 5),
        )
    )
    history = services["member"].get_history("M0000001")
    assert history[0]["beforeDate"]["customFields"] == {"职责": "旧"}
    assert history[0]["afterDate"]["customFields"] == {"职责": "新"}
