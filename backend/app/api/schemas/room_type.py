from decimal import Decimal

from pydantic import BaseModel, Field

class RoomTypeCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    capacity: int = Field(gt=0)
    base_rate: Decimal = Field(ge=0)
    season_coeff: Decimal = Field(default=Decimal("1.0"), gt=0)

class RoomTypeUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    capacity: int | None = Field(default=None, gt=0)
    base_rate: Decimal | None = Field(default=None, ge=0)
    season_coeff: Decimal | None = Field(default=None, gt=0)

class RoomTypeResponse(BaseModel):
    id: int
    title: str
    capacity: int
    base_rate: Decimal
    season_coeff: Decimal
    image_urls: list[str] = []