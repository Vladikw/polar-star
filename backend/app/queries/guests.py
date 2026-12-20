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


def get_guest_history(db: Session, guest_id: int) -> list[dict] | None:
    # Проверка на существование гостя
    guest = db.execute(
        text("""
            SELECT id
            FROM guests
            WHERE id = :guest_id
        """),
        {"guest_id": guest_id},
    ).mappings().first()

    if guest is None:
        return None

    # Получение историй бронирования и связанных с ними данных
    rows = db.execute(
        text("""
            SELECT
                b.id AS booking_id,
                b.number AS booking_number,
                b.check_in,
                b.check_out,
                b.guests_count,
                b.total_cost,
                bs.title AS booking_status,
                COALESCE(
                    json_agg(
                        json_build_object(
                            'room_id', r.id,
                            'room_number', r.number,
                            'hotel_id', h.id,
                            'hotel_name', h.name,
                            'hotel_address', h.address,
                            'actual_in', br.actual_in,
                            'actual_out', br.actual_out,
                            'room_cost', br.cost
                        )
                    ) FILTER (WHERE br.id IS NOT NULL),
                    '[]'::json
                ) AS rooms
            FROM bookings b
            JOIN booking_statuses bs
                ON bs.id = b.status_id
            LEFT JOIN booking_rooms br
                ON br.booking_id = b.id
            LEFT JOIN rooms r
                ON r.id = br.room_id
            LEFT JOIN hotels h
                ON h.id = r.hotel_id
            WHERE b.guest_id = :guest_id
            GROUP BY b.id, bs.title
            ORDER BY b.check_in DESC
        """),
        {"guest_id": guest_id},
    ).mappings().all()

    return [dict(row) for row in rows]