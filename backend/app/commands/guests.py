from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session


class CreateGuest(BaseModel):
    last_name: str = Field(min_length=1, max_length=100)
    first_name: str = Field(min_length=1, max_length=100)
    middle_name: str | None = None
    phone: str = Field(min_length=1, max_length=30)
    email: str | None = None
    consent_pd: bool = False


def create_guest(db: Session, cmd: CreateGuest, *, commit: bool = True) -> dict:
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