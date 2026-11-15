from sqlalchemy import text
from sqlalchemy.orm import Session


def search_guests(db: Session, query: str) -> list[dict]:
    rows = db.execute(
        text("""
            SELECT id, last_name, first_name, middle_name, phone, email, consent_pd
            FROM guests
            WHERE last_name ILIKE :pattern OR phone LIKE :pattern
            ORDER BY last_name, first_name
            LIMIT 20
        """),
        {"pattern": f"%{query.strip()}%"},
    ).mappings().all()
    return [dict(row) for row in rows]