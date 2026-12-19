
from sqlalchemy import text
from sqlalchemy.orm import Session


def list_bookings(
    db: Session,
    guest_id=None,
    hotel_id=None,
    status=None,
    check_in_from=None,
    check_in_to=None,
    check_out_from=None,
    check_out_to=None,
    booking_number=None,
    guest_last_name=None,
    room_number=None,
    limit=50,
    offset=0,
) -> list[dict]:

    conditions = []
    params = {
        "limit": limit,
        "offset": offset,
    }

    if guest_id is not None:
        conditions.append("b.guest_id = :guest_id")
        params["guest_id"] = guest_id

    if hotel_id is not None:
        conditions.append("h.id = :hotel_id")
        params["hotel_id"] = hotel_id

    if status is not None:
        conditions.append("bs.title = :status")
        params["status"] = status

    if booking_number:
        conditions.append("b.number ILIKE :booking_number")
        params["booking_number"] = f"%{booking_number.strip()}%"

    if guest_last_name:
        conditions.append("g.last_name ILIKE :guest_last_name")
        params["guest_last_name"] = f"%{guest_last_name.strip()}%"

    if room_number:
        conditions.append("r.number ILIKE :room_number")
        params["room_number"] = f"%{room_number.strip()}%"

    if check_in_from is not None:
        conditions.append("b.check_in >= :check_in_from")
        params["check_in_from"] = check_in_from

    if check_in_to is not None:
        conditions.append(
            "b.check_in < (:check_in_to + INTERVAL '1 day')"
        )
        params["check_in_to"] = check_in_to

    if check_out_from is not None:
        conditions.append("b.check_out >= :check_out_from")
        params["check_out_from"] = check_out_from

    if check_out_to is not None:
        conditions.append(
            "b.check_out < (:check_out_to + INTERVAL '1 day')"
        )
        params["check_out_to"] = check_out_to

    where = (
        "WHERE " + " AND ".join(conditions)
        if conditions
        else ""
    )

    rows = db.execute(
        text(f"""
            SELECT
                b.id,
                b.number,
                b.guest_id,
                g.last_name AS guest_last_name,
                g.last_name || ' ' || g.first_name AS guest_name,
                h.id AS hotel_id,
                h.name AS hotel_name,
                br.room_id,
                r.number AS room_number,
                b.check_in,
                b.check_out,
                b.guests_count,
                b.total_cost,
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
        """),
        params,
    ).mappings().all()

    return [dict(row) for row in rows]
