from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class RoomSearchRequest(BaseModel):
    check_in: date
    check_out: date
    guests_count: int = Field(ge=1)
    hotel_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def validate_dates(self):
        if self.check_out <= self.check_in:
            raise ValueError("Дата выезда должна быть позже даты заезда")
        return self

 
class AvailableRoomResponse(BaseModel):
    room_id: int
    hotel_id: int
    hotel_name: str
    number: str
    floor: int
    equipment: str | None
    room_type: str
    capacity: int
    total_cost: Decimal


class FloorPlanRoomResponse(BaseModel):
    room_id: int
    number: str
    floor: int
    plan_position: str | None
    room_type: str
    capacity: int
    is_free: bool