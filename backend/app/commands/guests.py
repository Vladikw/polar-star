from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.schemas.guest import GuestCreate, GuestUpdate


def create_guest(db: Session, cmd: GuestCreate, *, commit: bool = True) -> dict:
    row = db.execute(
        text("""
            INSERT INTO guests
                (last_name, first_name, middle_name, phone, email, consent_pd, consent_date)
            VALUES
                (:last_name, :first_name, :middle_name, :phone, :email,
                 :consent_pd,
                 CASE WHEN CAST(:consent_pd AS BOOLEAN) THEN CURRENT_TIMESTAMP END)
            RETURNING id, last_name, first_name, middle_name, phone, email, consent_pd
        """),
        cmd.model_dump(),
    ).mappings().one()
    if commit:
        db.commit()
    return dict(row)

def update_guest(
    db: Session,
    guest_id: int,
    cmd: GuestUpdate,
    *,
    commit: bool = True
) -> dict | None:
    data = cmd.model_dump(exclude_unset=True)

    # Названия полей берутся только из схемы GuestUpdate
    set_clause = ", ".join(
        f"{field} = :{field}" for field in data
    )

    data["guest_id"] = guest_id

    row = db.execute(
        text(f"""
            UPDATE guests
            SET {set_clause}
            WHERE id = :guest_id
            RETURNING
                id, last_name, first_name, middle_name,
                phone, email, consent_pd
        """),
        data,
    ).mappings().first()

    if row is None:
        return None

    if commit:
        db.commit()

    return dict(row)