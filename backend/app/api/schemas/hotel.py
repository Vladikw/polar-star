from decimal import Decimal

from pydantic import BaseModel


class HotelResponse(BaseModel):
    id: int
    name: str
    place: str | None
    description: str | None
    image_url: str | None
    min_price: Decimal | None