from datetime import date, datetime, time

from sqlalchemy import text
from sqlalchemy.orm import Session

def list_event_logs(
    db: Session,
    employee_id: int | None = None,
    action_type: str | None = None,
    object_type: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[dict]:
    conditions = []
    params: dict = {"limit": limit, "offset": offset}

    if employee_id is not None:
        conditions.append("e.employee_id = :employee_id")
        params["employee_id"] = employee_id
    if action_type:
        conditions.append("e.action_type = :action_type")
        params["action_type"] = action_type
    if object_type:
        conditions.append("e.object_type = :object_type")
        params["object_type"] = object_type
    if date_from is not None:
        conditions.append('e."timestamp" >= :date_from')
        params["date_from"] = datetime.combine(date_from, time.min)
    if date_to is not None:
        conditions.append('e."timestamp" < :date_to')
        params["date_to"] = datetime.combine(date_to, time.max)

    where = " WHERE " + " AND ".join(conditions) if conditions else ""

    rows = db.execute(
        text(f"""
            SELECT e.id, e.employee_id,
                   NULLIF(TRIM(COALESCE(emp.last_name, '') || ' ' || COALESCE(emp.first_name, '')), '') AS employee_name,
                   e."timestamp", e.action_type, e.object_type, e.object_id,
                   e.old_value, e.new_value
            FROM event_logs e
            LEFT JOIN employees emp ON emp.id = e.employee_id
            {where}
            ORDER BY e."timestamp" DESC, e.id DESC
            LIMIT :limit OFFSET :offset
        """),
        params,
    ).mappings().all()
    return [dict(row) for row in rows]