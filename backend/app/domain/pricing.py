from datetime import datetime
from decimal import Decimal


def count_nights(check_in: datetime, check_out: datetime) -> int:
    return max((check_out.date() - check_in.date()).days, 1)


def calc_cost(
    base_rate: Decimal,
    season_coeff: Decimal,
    check_in: datetime,
    check_out: datetime,
) -> Decimal:
    nights = count_nights(check_in, check_out)
    return (base_rate * season_coeff * nights).quantize(Decimal("0.01"))