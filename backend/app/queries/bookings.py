from sqlalchemy import text
from sqlalchemy.orm import Session


def list_bookings(db: Session, booking_number=None, guest_id=None,
                  hotel_id=None, status=None, check_in_from=None,
                  check_in_to=None, limit=50, offset=0) -> list[dict]:

    conditions = []
    params = {"limit": limit, "offset": offset}

    if booking_number is not None:
        conditions.append("b.number ILIKE :booking_number")
        params["booking_number"] = f"%{booking_number.strip()}%"

    if guest_id is not None:
        conditions.append("b.guest_id = :guest_id")
        params["guest_id"] = guest_id

    if hotel_id is not None:
        conditions.append("r.hotel_id = :hotel_id")
        params["hotel_id"] = hotel_id

    if status is not None:
        conditions.append("bs.title = :status")
        params["status"] = status

    if check_in_from is not None:
        conditions.append("b.check_in >= :check_in_from")
        params["check_in_from"] = check_in_from

    if check_in_to is not None:
        conditions.append("b.check_in < (:check_in_to + INTERVAL '1 day')")
        params["check_in_to"] = check_in_to

    where = " WHERE " + " AND ".join(conditions) if conditions else ""

    rows = db.execute(text(f"""
        SELECT b.id, b.number, b.guest_id,
               g.last_name || ' ' || g.first_name AS guest_name,
               br.room_id, r.number AS room_number, h.name AS hotel_name,
               b.check_in, b.check_out, b.guests_count, b.total_cost,
               bs.title AS status
        FROM bookings b
        JOIN guests g ON g.id = b.guest_id
        JOIN booking_statuses bs ON bs.id = b.status_id
        JOIN booking_rooms br ON br.booking_id = b.id
        JOIN rooms r ON r.id = br.room_id
        JOIN hotels h ON h.id = r.hotel_id
        {where}
        ORDER BY b.id DESC
        LIMIT :limit OFFSET :offset
    """), params).mappings().all()

    return [dict(row) for row in rows]