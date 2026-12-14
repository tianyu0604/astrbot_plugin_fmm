from sqlalchemy import Boolean, Column, DateTime, Integer, MetaData, String, Table, Text

main_metadata = MetaData()

archive_field = Table(
    "archive_field",
    main_metadata,
    Column("id", String(36), primary_key=True),
    Column("name", String(255), nullable=False),
    Column("type", String(50), nullable=False),
    Column("type_label", String(255), nullable=False),
    Column("options", Text, nullable=True),
    Column("used", Boolean, nullable=False, default=False),
    Column("hidden", Boolean, nullable=False, default=False),
    Column("category", Integer, nullable=False),
    Column("display_order", Integer, nullable=False),
    Column("is_delete", Boolean, nullable=False, default=False),
    Column("create_time", DateTime, nullable=True),
    Column("update_time", DateTime, nullable=True),
)

member_archive_history = Table(
    "member_archive_history",
    main_metadata,
    Column("id", String(36), primary_key=True),
    Column("member_id", String(8), nullable=False),
    Column("reason", String(500), nullable=False),
    Column("before_date", Text, nullable=True),
    Column("after_date", Text, nullable=True),
    Column("update_time", DateTime, nullable=False),
)

export_history = Table(
    "export_history",
    main_metadata,
    Column("id", String(36), primary_key=True),
    Column("title", String(255), nullable=True),
    Column("filter", Text, nullable=True),
    Column("selected_fields", Text, nullable=True),
    Column("sort_rules", Text, nullable=True),
    Column("create_time", DateTime, nullable=True),
    Column("is_deleted", Boolean, nullable=False, default=False),
    Column("deleted_time", DateTime, nullable=True),
)

member_metadata = MetaData()

fm_member = Table(
    "fm_member",
    member_metadata,
    Column("member_id", String(8), primary_key=True),
    Column("member_name", String(7), nullable=False),
    Column("sex", String(255), nullable=False),
    Column("member_phone", String(11), nullable=False),
    Column("member_pwd", String(32), nullable=True),
    Column("member_department", String(20), nullable=False),
    Column("member_group", String(20), nullable=True),
    Column("member_job", String(50), nullable=True),
    Column("member_professional_title", String(10), nullable=True),
    Column("member_rank", String(5), nullable=False),
    Column("member_faculty", String(20), nullable=False),
    Column("member_major", String(20), nullable=False),
    Column("member_achi", String(500), nullable=True),
    Column("create_time", String(20), nullable=False),
    Column("stop_time", String(20), nullable=True),
    Column("member_state", String(255), nullable=False),
    Column("write_user", String(8), nullable=False),
    Column("info_state", String(255), nullable=False),
    Column("power", String(30), nullable=True),
    Column("member_photo", String(100), nullable=True),
    Column("member_email", String(30), nullable=False),
    Column("code_name", String(255), nullable=True),
    Column("QQ", String(255), nullable=False),
    Column("custom_fields", Text, nullable=True),
)
