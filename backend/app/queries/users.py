from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException

_EMPLOYEE_SELECT = """
    SELECT e.id, e.hotel_id, h.name AS hotel_name,
           e.role_id, r.title AS role_title,
           e.login, e.last_name, e.first_name, e.middle_name, e.is_blocked
    FROM employees e
    LEFT JOIN hotels h ON h.id = e.hotel_id
    JOIN roles r ON r.id = e.role_id
"""

def list_employees(db: Session, role_id: int | None = None,
                   is_blocked: bool | None = None) -> list[dict]:
    conditions, params = [], {}
    if role_id is not None:
        conditions.append("e.role_id = :role_id")
        params["role_id"] = role_id
    if is_blocked is not None:
        conditions.append("e.is_blocked = :is_blocked")
        params["is_blocked"] = is_blocked
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    rows = db.execute(
        text(f"{_EMPLOYEE_SELECT} {where} ORDER BY e.last_name, e.first_name"), params
    ).mappings().all()
    return [dict(row) for row in rows]

def get_employee(db: Session, employee_id: int) -> dict:
    row = db.execute(
        text(f"{_EMPLOYEE_SELECT} WHERE e.id = :id"), {"id": employee_id}
    ).mappings().first()
    if row is None:
        raise NotFoundException("Сотрудник не найден")
    return dict(row)