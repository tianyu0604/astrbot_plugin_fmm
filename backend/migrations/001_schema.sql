CREATE TABLE IF NOT EXISTS archive_field (
    id VARCHAR(36) NOT NULL,
    name VARCHAR(255) NOT NULL,
    type VARCHAR(50) NOT NULL,
    type_label VARCHAR(255) NOT NULL,
    options LONGTEXT NULL,
    used TINYINT(1) NOT NULL DEFAULT 0,
    hidden TINYINT(1) NOT NULL DEFAULT 0,
    category INT NOT NULL DEFAULT 1,
    display_order INT NOT NULL DEFAULT 0,
    is_delete TINYINT(1) NOT NULL DEFAULT 0,
    create_time DATETIME NULL,
    update_time DATETIME NULL,
    PRIMARY KEY (id),
    KEY idx_archive_field_order (is_delete, display_order)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS member_archive_history (
    id VARCHAR(36) NOT NULL,
    member_id VARCHAR(8) NOT NULL,
    reason VARCHAR(500) NOT NULL,
    before_date JSON NULL,
    after_date JSON NULL,
    update_time DATETIME NOT NULL,
    PRIMARY KEY (id),
    KEY idx_member_history_member (member_id, update_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS export_history (
    id VARCHAR(36) NOT NULL,
    title VARCHAR(255) NULL,
    filter JSON NULL,
    selected_fields JSON NULL,
    sort_rules JSON NULL,
    create_time DATETIME NULL,
    is_deleted TINYINT(1) NOT NULL DEFAULT 0,
    deleted_time DATETIME NULL,
    PRIMARY KEY (id),
    KEY idx_export_history_list (is_deleted, create_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
