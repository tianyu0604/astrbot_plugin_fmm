from __future__ import annotations

from fastapi import APIRouter, Depends

from ..domain.constants import API_PREFIX
from .dependencies import check_rate_limit, require_session
from .routes import archive_field, auth, export_roster, member

router = APIRouter(prefix=API_PREFIX)
router.include_router(auth.router)

protected = APIRouter(dependencies=[Depends(require_session), Depends(check_rate_limit)])
protected.include_router(archive_field.router)
protected.include_router(member.router)
protected.include_router(export_roster.router)
router.include_router(protected)
