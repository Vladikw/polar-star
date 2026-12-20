from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.exceptions import InvalidStatusException, RoomNotFoundException
from app.services.audit_service import write_log

class ChangeRoomStatus(BaseModel):
    status_id: int = Field(gt=0)
    employee_id: int | None = Field(default=None, gt=0)

def change_room_status(db: Session, room_id: int, cmd: ChangeRoomStatus) -> dict:
    room = db.execute(
        text("""
            SELECT r.id, r.status_id, rs.title AS status_title
            FROM rooms r
            JOIN room_statuses rs ON rs.id = r.status_id
            WHERE r.id = :room_id
            FOR UPDATE OF r
        """),
        {"room_id": room_id},
    ).mappings().first()
    if room is None:
        raise RoomNotFoundException()

    new_status = db.execute(
        text("SELECT id, title FROM room_statuses WHERE id = :status_id"),
        {"status_id": cmd.status_id},
    ).mappings().first()
    if new_status is None:
        raise InvalidStatusException()

    if room["status_id"] != cmd.status_id:
        db.execute(
            text("UPDATE rooms SET status_id = :status_id WHERE id = :room_id"),
            {"status_id": cmd.status_id, "room_id": room_id},
        )
        write_log(
            db,
            employee_id=cmd.employee_id,
            action_type="Смена статуса",
            object_type="room",
            object_id=room_id,
            old_value=room["status_title"],
            new_value=new_status["title"],
        )
        db.commit()

    return {"id": room["id"], "status_id": cmd.status_id, "status": new_status["title"]}