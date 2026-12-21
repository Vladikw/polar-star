from datetime import datetime
from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class BookingStatus(Base):
    __tablename__ = "booking_statuses"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(50), unique=True)


class BookingSource(Base):
    __tablename__ = "booking_sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(50), unique=True)


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(primary_key=True)
    guest_id: Mapped[int] = mapped_column(ForeignKey("guests.id"))
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"))
    responsible_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"))
    status_id: Mapped[int] = mapped_column(ForeignKey("booking_statuses.id"))
    source_id: Mapped[int] = mapped_column(ForeignKey("booking_sources.id"))
    number: Mapped[str] = mapped_column(String(30), unique=True)
    check_in: Mapped[datetime]
    check_out: Mapped[datetime]
    guests_count: Mapped[int]
    total_cost: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), server_default=text("0")
    )
    created_at: Mapped[datetime] = mapped_column(
        server_default=func.current_timestamp()
    )


class BookingRoom(Base):
    __tablename__ = "booking_rooms"

    id: Mapped[int] = mapped_column(primary_key=True)
    booking_id: Mapped[int] = mapped_column(
        ForeignKey("bookings.id", ondelete="CASCADE")
    )
    room_id: Mapped[int] = mapped_column(ForeignKey("rooms.id"))
    cost: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    actual_in: Mapped[datetime | None]
    actual_out: Mapped[datetime | None]