from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.queries.audit import list_event_logs

from app.core.permissions import require_permission

router = APIRouter(prefix="/audit", tags=["Журнал событий"])


@router.get("")
def index(
    employee_id: int | None = None,
    action_type: str | None = None,
    object_type: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_employee=Depends(require_permission("audit.read")),
) -> list[dict]:
    return list_event_logs(
        db,
        employee_id=employee_id,
        action_type=action_type,
        object_type=object_type,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
    )