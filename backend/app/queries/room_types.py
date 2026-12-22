from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException

def list_room_types(db: Session) -> list[dict]:
    rows = db.execute(
        text("SELECT id, title, capacity, base_rate, season_coeff, image_urls FROM room_types ORDER BY id")
    ).mappings().all()
    return [dict(row) for row in rows]

def get_room_type(db: Session, room_type_id: int) -> dict:
    row = db.execute(
        text("SELECT id, title, capacity, base_rate, season_coeff, image_urls FROM room_types WHERE id = :id"),
        {"id": room_type_id},
    ).mappings().first()
    if row is None:
        raise NotFoundException("Тип номера не найден")
    return dict(row)