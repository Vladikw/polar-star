from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.exceptions import BookingNotFoundException


def get_booking_responsible_candidates(
    db: Session,
    booking_id: int,
) -> list[dict]:

    booking = db.execute(
        text("""
            SELECT h.id AS hotel_id
            FROM bookings b
            JOIN booking_rooms br ON br.booking_id = b.id
            JOIN rooms r ON r.id = br.room_id
            JOIN hotels h ON h.id = r.hotel_id
            WHERE b.id = :booking_id
            LIMIT 1
        """),
        {"booking_id": booking_id},
    ).mappings().first()

    if booking is None:
        raise BookingNotFoundException()

    rows = db.execute(
        text("""
            SELECT
                e.id,
                e.last_name,
                e.first_name,
                e.middle_name,
                e.hotel_id,
                ro.title AS role_title
            FROM employees e
            JOIN roles ro ON ro.id = e.role_id
            WHERE e.is_blocked = false
              AND (
                  e.hotel_id = :hotel_id
                  OR e.hotel_id IS NULL
              )
            ORDER BY e.last_name, e.first_name
        """),
        {"hotel_id": booking["hotel_id"]},
    ).mappings().all()

    return [dict(row) for row in rows]