from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

from app.api.schemas.guest import GuestCreate
 
class BookingCreate(BaseModel):
    room_id: int = Field(gt=0)
    check_in: date
    check_out: date
    guests_count: int = Field(ge=1)

    guest_id: int | None = Field(default=None, gt=0)
    guest: GuestCreate | None = None

    @model_validator(mode="after")
    def validate_booking(self):
        if self.check_out <= self.check_in:
            raise ValueError("Дата выезда должна быть позже даты заезда")
        if (self.guest_id is None) == (self.guest is None):
            raise ValueError("Укажите либо существующего гостя, либо данные нового гостя")
        return self

 
class BookingUpdateDates(BaseModel):
    check_in: date
    check_out: date

    @model_validator(mode="after")
    def validate_dates(self):
        if self.check_out <= self.check_in:
            raise ValueError("Дата выезда должна быть позже даты заезда")
        return self

 
class BookingShortResponse(BaseModel):
    id: int
    number: str
    total_cost: Decimal

 
class BookingResponse(BaseModel):
    id: int
    number: str
    guest_id: int
    room_id: int
    check_in: datetime
    check_out: datetime
    guests_count: int
    total_cost: Decimal
    status: str

 
class BookingListItem(BaseModel):
    id: int
    number: str
    guest_id: int
    guest_name: str
    room_id: int
    room_number: str
    hotel_name: str
    check_in: datetime
    check_out: datetime
    guests_count: int
    total_cost: Decimal
    status: str
 
class BookingFilter(BaseModel):
    guest_id: int | None = None
    hotel_id: int | None = None
    status: str | None = None
    check_in_from: date | None = None
    check_in_to: date | None = None
    limit: int = Field(default=50, ge=1, le=200)
    offset: int = Field(default=0, ge=0)