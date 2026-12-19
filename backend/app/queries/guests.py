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

def get_guest_history(db: Session, guest_id: int) -> list[dict]:
    from app.core.exceptions import GuestNotFoundException

    guest = db.execute(
        text("SELECT id FROM guests WHERE id = :id"),
        {"id": guest_id},
    ).first()

    if guest is None:
        raise GuestNotFoundException()

    rows = db.execute(text("""
        SELECT
            b.id AS booking_id,
            b.number AS booking_number,
            b.check_in AS planned_check_in,
            b.check_out AS planned_check_out,
            MIN(br.actual_in) AS actual_in,
            MAX(br.actual_out) AS actual_out,
            ARRAY_AGG(r.number ORDER BY r.number) AS room_numbers,
            b.guests_count,
            b.total_cost
        FROM bookings b
        JOIN booking_statuses bs ON bs.id = b.status_id
        JOIN booking_rooms br ON br.booking_id = b.id
        JOIN rooms r ON r.id = br.room_id
        WHERE b.guest_id = :guest_id
          AND bs.title = 'Завершено'
        GROUP BY b.id
        ORDER BY MAX(br.actual_out) DESC
    """), {"guest_id": guest_id}).mappings().all()

    return [dict(row) for row in rows]