from __future__ import annotations

import os

import pytest
from sqlalchemy import func, select

from fmm_api.config import load_config
from fmm_api.infrastructure.mysql import Database
from fmm_api.infrastructure.repositories.archive_field_repo import MySQLArchiveFieldRepository
from fmm_api.infrastructure.repositories.member_repo import MySQLMemberRepository
from fmm_api.domain.models import MemberFilter
from fmm_api.infrastructure.tables import archive_field


@pytest.mark.skipif(
    os.getenv("FMM_RUN_MYSQL_TESTS") != "1",
    reason="set FMM_RUN_MYSQL_TESTS=1 to run MySQL integration checks",
)
def test_configured_mysql_schema_is_readable():
    settings = load_config("dev")
    database = Database(settings.mysql, settings.member_mysql)
    try:
        with database.main_session() as session:
            fields = session.execute(select(func.count()).select_from(archive_field)).scalar_one()
            archive_repo = MySQLArchiveFieldRepository()
            assert len(archive_repo.list_fields(session)) <= fields
            member_repo = MySQLMemberRepository(settings.member_mysql.database)
            page = member_repo.page(session, MemberFilter(), 1, 1)
            assert page.page == 1
            assert page.page_size == 1
            assert page.total >= 0
            assert len(page.members) <= 1
    finally:
        database.close()
