from typing import Any


class AppException(Exception):
    status_code: int = 500
    code: str = "internal_error"
    message: str = "Внутренняя ошибка сервера"

    def __init__(
        self,
        message: str | None = None,
        *,
        code: str | None = None,
        extra: dict[str, Any] | None = None,
    ):
        if message:
            self.message = message
        if code:
            self.code = code
        self.extra = extra or {}

    def to_dict(self) -> dict[str, Any]:
        data = {
            "error": {
                "code": self.code,
                "message": self.message,
            }
        }
        if self.extra:
            data["error"]["extra"] = self.extra
        return data


# ---------- 404 ----------
class NotFoundException(AppException):
    status_code = 404
    code = "not_found"
    message = "Объект не найден"


class GuestNotFoundException(NotFoundException):
    code = "guest_not_found"
    message = "Гость не найден"


class RoomNotFoundException(NotFoundException):
    code = "room_not_found"
    message = "Номер не найден"


class BookingNotFoundException(NotFoundException):
    code = "booking_not_found"
    message = "Бронирование не найдено"

class EmployeeNotFoundException(NotFoundException):
    code = "employee_not_found"
    message = "Сотрудник не найден или недоступен для назначения"


# ---------- 400 ----------
class BadRequestException(AppException):
    status_code = 400
    code = "bad_request"
    message = "Некорректный запрос"


class ConsentRequiredException(BadRequestException):
    code = "consent_required"
    message = "Нет согласия гостя на обработку персональных данных"


class CapacityExceededException(BadRequestException):
    code = "capacity_exceeded"
    message = "Номер не вмещает указанное число гостей"


class InvalidDateRangeException(BadRequestException):
    code = "invalid_date_range"
    message = "Дата выезда должна быть позже даты заезда"


# ---------- 409 ----------
class ConflictException(AppException):
    status_code = 409
    code = "conflict"
    message = "Конфликт данных"


class RoomNotAvailableException(ConflictException):
    code = "room_not_available"
    message = "Номер уже занят на выбранные даты"

    def __init__(self, room_id: int):
        super().__init__(extra={"room_id": room_id})


class BookingAlreadyCancelledException(ConflictException):
    code = "booking_already_cancelled"
    message = "Бронирование не найдено или уже отменено"


# ---------- 403 ----------
class ForbiddenException(AppException):
    status_code = 403
    code = "forbidden"
    message = "Недостаточно прав для выполнения операции"
class InvalidStatusException(BadRequestException):
    code = "invalid_status"
    message = "Указанный статус не существует"