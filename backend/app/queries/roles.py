from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException

def list_roles(db: Session) -> list[dict]:
    rows = db.execute(text("SELECT id, title, rights FROM roles ORDER BY id")).mappings().all()
    return [dict(row) for row in rows]

def get_role(db: Session, role_id: int) -> dict:
    row = db.execute(
        text("SELECT id, title, rights FROM roles WHERE id = :id"), {"id": role_id}
    ).mappings().first()
    if row is None:
        raise NotFoundException("Роль не найдена")
    return dict(row)