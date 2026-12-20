from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

from app.api.schemas.guest import GuestCreate
 

class BookingCreate(BaseModel):
    room_ids: list[int] = Field(min_length=1)
    check_in: date
    check_out: date
    guests_count: int = Field(ge=1)

    guest_id: int | None = Field(default=None, gt=0)
    guest: GuestCreate | None = None

    @model_validator(mode="before")
    @classmethod
    def support_single_room(cls, data):
        if isinstance(data, dict):
            data = data.copy()
 
            if "room_ids" not in data and "room_id" in data:
                data["room_ids"] = [data.pop("room_id")]

        return data

    @model_validator(mode="after")
    def validate_booking(self):
        if self.check_out <= self.check_in:
            raise ValueError("Дата выезда должна быть позже даты заезда")

        if any(room_id <= 0 for room_id in self.room_ids):
            raise ValueError("ID номеров должны быть положительными")

        if len(self.room_ids) != len(set(self.room_ids)):
            raise ValueError("Нельзя выбрать один номер несколько раз")

        if self.guest_id is None and self.guest is None:
            raise ValueError(
                "Укажите существующего гостя или данные нового гостя"
            )

        if self.guest_id is not None and self.guest is not None:
            raise ValueError(
                "Укажите либо guest_id, либо данные нового гостя"
            )

        return self
 

class BookingUpdateDates(BaseModel):
    check_in: date
    check_out: date

    @model_validator(mode="after")
    def validate_dates(self):
        if self.check_out <= self.check_in:
            raise ValueError("Дата выезда должна быть позже даты заезда")
        return self


class BookingUpdate(BaseModel):
    check_in: date | None = None
    check_out: date | None = None
    guests_count: int | None = Field(default=None, ge=1)
    room_id: int | None = Field(default=None, gt=0)

    # хотя бы одно поле
    @model_validator(mode="after")
    def validate_dates(self):
        if all(
            v is None
            for v in (
                self.check_in,
                self.check_out,
                self.guests_count,
                self.room_id,
            )
        ):
            raise ValueError("Укажите хотя бы одно поле для изменения")

        if self.check_in and self.check_out and self.check_out <= self.check_in:
            raise ValueError("Дата выезда должна быть позже даты заезда")

        if (self.check_in is None) != (self.check_out is None):
            raise ValueError("Укажите обе даты: check_in и check_out")

        return self
 

class BookingShortResponse(BaseModel):
    id: int
    number: str
    total_cost: Decimal


class BookingResponse(BaseModel):
    id: int
    number: str
    guest_id: int
    guest_last_name: str
    guest_first_name: str
    guest_middle_name: str | None
    guest_phone: str
    guest_email: str | None
    hotel_id: int
    hotel_name: str
    hotel_address: str
    room_ids: list[int]
    room_numbers: list[str]
    check_in: datetime
    check_out: datetime
    guests_count: int
    total_cost: Decimal
    status: str
    created_at: datetime
    booking_source: str
    responsible_name: str | None = None
    responsible_id: int | None

 
class BookingListItem(BaseModel):
    id: int
    number: str
    guest_id: int
    guest_last_name: str
    guest_name: str
    hotel_id: int
    hotel_name: str
    room_id: int
    room_number: str
    check_in: datetime
    check_out: datetime
    guests_count: int
    total_cost: Decimal
    status: str
 

class BookingFilter(BaseModel):
    guest_id: int | None = None
    hotel_id: int | None = None
    status: str | None = None

    booking_number: str | None = None
    guest_last_name: str | None = None
    room_number: str | None = None

    check_in_from: date | None = None
    check_in_to: date | None = None
    check_out_from: date | None = None
    check_out_to: date | None = None

    limit: int = Field(default=50, ge=1, le=200)
    offset: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def validate_date_ranges(self):
        if (
            self.check_in_from is not None
            and self.check_in_to is not None
            and self.check_in_from > self.check_in_to
        ):
            raise ValueError("Начало периода заезда позже его окончания")

        if (
            self.check_out_from is not None
            and self.check_out_to is not None
            and self.check_out_from > self.check_out_to
        ):
            raise ValueError("Начало периода выезда позже его окончания")

        return self


class BookingResponsibleUpdate(BaseModel):
    responsible_id: int | None


class ResponsibleCandidate(BaseModel):
    id: int
    last_name: str
    first_name: str
    middle_name: str | None
    hotel_id: int | None
    role_title: str
