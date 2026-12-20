from sqlalchemy import text
from sqlalchemy.orm import Session

def write_log(
    db: Session,
    *,
    action_type: str,
    object_type: str,
    object_id: int,
    employee_id: int | None = None,
    old_value: str | None = None,
    new_value: str | None = None,
) -> None:
    db.execute(
        text("""
            INSERT INTO event_logs
                (employee_id, action_type, object_type, object_id, old_value, new_value)
            VALUES
                (:employee_id, :action_type, :object_type, :object_id, :old_value, :new_value)
        """),
        {
            "employee_id": employee_id,
            "action_type": action_type,
            "object_type": object_type,
            "object_id": object_id,
            "old_value": old_value,
            "new_value": new_value,
        },
    )