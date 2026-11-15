from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class RoomType(Base):
    __tablename__ = "room_types"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(100), unique=True)
    capacity: Mapped[int]
    base_rate: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    season_coeff: Mapped[Decimal] = mapped_column(
        Numeric(6, 3), server_default=text("1.0")
    )


class RoomStatus(Base):
    __tablename__ = "room_statuses"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(50), unique=True)


class Room(Base):
    __tablename__ = "rooms"

    id: Mapped[int] = mapped_column(primary_key=True)
    hotel_id: Mapped[int] = mapped_column(ForeignKey("hotels.id"))
    room_type_id: Mapped[int] = mapped_column(ForeignKey("room_types.id"))
    status_id: Mapped[int] = mapped_column(ForeignKey("room_statuses.id"))
    number: Mapped[str] = mapped_column(String(20))
    floor: Mapped[int]
    equipment: Mapped[str | None] = mapped_column(Text)
    plan_position: Mapped[str | None] = mapped_column(Text)