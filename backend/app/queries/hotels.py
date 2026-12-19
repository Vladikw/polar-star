from sqlalchemy import text
from sqlalchemy.orm import Session


def list_hotels(db: Session) -> list[dict]:
    rows = db.execute(text("""
        SELECT h.id, h.name, h.place, h.description, h.image_url,
               MIN(rt.base_rate) AS min_price
        FROM hotels h
        LEFT JOIN rooms r ON r.hotel_id = h.id
        LEFT JOIN room_types rt ON rt.id = r.room_type_id
        GROUP BY h.id
        ORDER BY h.id
    """)).mappings().all()
    return [dict(row) for row in rows]