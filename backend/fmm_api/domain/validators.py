from __future__ import annotations

import math
import re
from datetime import datetime
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .constants import MEMBER_LIMITS, MEMBER_REQUIRED
from .errors import DomainError

DATE_FORMAT = "%Y-%m-%d"
DATE_ERROR = "日期格式必须是YYYY-MM-DD或YYYY-MM-DD HH:mm:ss"


def normalize_date_value(value: str, allow_until: bool = False) -> str:
    value = value.strip()
    if allow_until and value == "至今":
        return value
    if len(value) < len("2006-01-02"):
        raise DomainError(DATE_ERROR)
    date_value = value[: len("2006-01-02")]
    try:
        datetime.strptime(date_value, DATE_FORMAT)
    except ValueError as exc:
        raise DomainError(DATE_ERROR) from exc
    return date_value


def normalize_member_dates(payload: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(payload)
    try:
        normalized["createTime"] = normalize_date_value(str(normalized.get("createTime") or ""))
    except DomainError as exc:
        raise DomainError(f"任职时间{exc}") from exc
    stop_time = normalized.get("stopTime")
    if stop_time is None or not str(stop_time).strip():
        normalized["stopTime"] = None
        return normalized
    try:
        normalized["stopTime"] = normalize_date_value(str(stop_time), True)
    except DomainError as exc:
        raise DomainError(f"结束时间{exc}") from exc
    return normalized


def validate_member_request(payload: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    for key in MEMBER_REQUIRED:
        value = payload.get(key)
        if not isinstance(value, str) or not value.strip():
            problems.append(f"{key}不能为空")
    for key, limit in MEMBER_LIMITS.items():
        value = payload.get(key)
        if isinstance(value, str) and len(value) > limit:
            problems.append(f"{key}不能超过{limit}个字符")
    if payload.get("sex") not in ("男", "女", "未知"):
        problems.append("性别必须是男、女或未知")
    if payload.get("memberState") not in ("在职", "劝退", "光荣退休"):
        problems.append("成员状态无效")
    if payload.get("infoState") not in ("在线", "下线"):
        problems.append("成员信息状态必须是在线或下线")
    create_time = payload.get("createTime")
    if not isinstance(create_time, str) or not _is_date(create_time):
        problems.append("任职时间必须是YYYY-MM-DD")
    stop_time = payload.get("stopTime")
    if stop_time not in (None, "", "至今") and (not isinstance(stop_time, str) or not _is_date(stop_time)):
        problems.append("结束时间必须是YYYY-MM-DD或至今")
    return sorted(problems)


def _is_date(value: str) -> bool:
    try:
        datetime.strptime(value, DATE_FORMAT)
        return True
    except ValueError:
        return False


def is_empty_image_value(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, list):
        return len(value) == 0
    return False


def crop_photo(photo: list[str]) -> list[str]:
    photos: list[str] = []
    for raw in photo:
        value = raw.strip()
        if not value:
            continue
        parts = urlsplit(value)
        host = (parts.hostname or "").lower()
        if host != "mcdd.top" and not host.endswith(".mcdd.top"):
            photos.append(value)
            continue
        query = dict(parse_qsl(parts.query, keep_blank_values=True))
        if "x-oss-process" not in query:
            query["x-oss-process"] = "image/resize,m_fill,w_400,h_300"
        photos.append(urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment)))
    return photos


def validate_number(value: Any) -> float | None:
    if isinstance(value, bool):
        raise DomainError("number")
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, int):
        return float(value)
    if isinstance(value, str):
        if not value.strip():
            return None
        try:
            parsed = float(value)
        except ValueError:
            return None
        return parsed if math.isfinite(parsed) else None
    return None


QQ_PATTERN = re.compile(r"[1-9][0-9]{4,11}\Z")
