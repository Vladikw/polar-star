from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.booking import BookingStatus, BookingSource
from app.models.employee import Role


class ReferenceData:
    def __init__(self):
        self.booking_statuses: dict[str, int] = {}
        self.booking_sources: dict[str, int] = {}
        self.roles: dict[str, int] = {}
    def load(self, db: Session):
        self.booking_statuses = self._load_table(
            db,
            BookingStatus,
            {"created", "confirmed", "in_progress", "completed", "cancelled"},
        )
        self.booking_sources = self._load_table(
            db,
            BookingSource,
            {"website", "admin"},
        )
        self.roles = self._load_table(
            db,
            Role,
            {"admin", "manager", "system_admin"},
        )

    @staticmethod
    def _load_table(db, model, required_codes: set[str]) -> dict[str, int]:
        rows = db.execute(select(model)).scalars().all()
        result = {}
        for row in rows:
            if row.code in result:
                raise RuntimeError(
                    f"Дублирующийся код {row.code!r} в таблице {model.__tablename__}"
                )
            result[row.code] = row.id

        missing = required_codes - result.keys()

        if missing:
            raise RuntimeError(
                f"В таблице {model.__tablename__} отсутствуют обязательные коды: "
                f"{', '.join(sorted(missing))}"
            )
        return result


references = ReferenceData()