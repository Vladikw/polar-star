import smtplib
from email.message import EmailMessage

from app.core.config import (
    NOTIFY_EMAIL,
    SMTP_FROM,
    SMTP_HOST,
    SMTP_PASSWORD,
    SMTP_PORT,
    SMTP_USER,
    SMTP_USE_SSL,
    SMTP_USE_TLS,
)

def _build_message(to_email: str, subject: str, body: str) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = SMTP_FROM
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)
    return msg

def _send(msg: EmailMessage) -> None:
    if SMTP_USE_SSL:
        server = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=15)
    else:
        server = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15)

    with server:
        if SMTP_USE_TLS and not SMTP_USE_SSL:
            server.starttls()
        if SMTP_USER:
            server.login(SMTP_USER, SMTP_PASSWORD)
        server.send_message(msg)

def _deliver(recipients: list[str], subject: str, body: str, label: str) -> bool:
    if not recipients:
        print(f"[email] Получатели для «{label}» не заданы — письмо не отправлено")
        return False

    msg = _build_message(", ".join(recipients), subject, body)

    if not SMTP_HOST:
        print("=" * 60)
        print(f"[email] SMTP не настроен — «{label}» выведено в консоль")
        print(f"Кому: {', '.join(recipients)}\nТема: {subject}\n\n{body}")
        print("=" * 60)
        return True

    _send(msg)
    return True

def send_booking_confirmation(booking: dict) -> bool:
    """Письмо гостю после успешной оплаты брони."""
    to_email = booking.get("guest_email")
    if not to_email:
        print(f"[email] У брони {booking.get('number')} нет email гостя — письмо не отправлено")
        return False

    subject = f"Бронирование {booking['number']} подтверждено — «Полярная звезда»"
    body = (
        f"Здравствуйте, {booking.get('guest_first_name') or ''}!\n\n"
        f"Оплата бронирования {booking['number']} прошла успешно.\n"
        f"Отель: {booking.get('hotel_name')}, {booking.get('hotel_address')}\n"
        f"Номера: {', '.join(booking.get('room_numbers') or [])}\n"
        f"Заезд: {booking.get('check_in')}\n"
        f"Выезд: {booking.get('check_out')}\n"
        f"Гостей: {booking.get('guests_count')}\n"
        f"Сумма: {booking.get('total_cost')} руб.\n\n"
        f"Ждём вас!\nСеть мини-отелей «Полярная звезда»"
    )
    return _deliver([to_email], subject, body, "подтверждение брони")

def send_transfer_notification(
    booking: dict,
    old_hotel_name: str,
    old_room_number: str,
    new_hotel_name: str,
    new_room_number: str,
    recipients: list[str],
) -> bool:
    """Уведомление руководителю и администратору принимающего отеля при переносе между отелями (A4)."""
    subject = f"Перенос брони {booking.get('number')} в другой отель — «Полярная звезда»"
    body = (
        f"Бронирование {booking.get('number')} перенесено в другой отель.\n\n"
        f"Гость: {booking.get('guest_last_name') or ''} {booking.get('guest_first_name') or ''}".rstrip() + "\n"
        f"Телефон: {booking.get('guest_phone') or '—'}\n"
        f"Было: {old_hotel_name}, номер {old_room_number}\n"
        f"Стало: {new_hotel_name}, номер {new_room_number}\n"
        f"Заезд: {booking.get('check_in')}\n"
        f"Выезд: {booking.get('check_out')}\n"
        f"Гостей: {booking.get('guests_count')}\n"
        f"Сумма: {booking.get('total_cost')} руб.\n"
    )
    return _deliver(recipients, subject, body, "перенос между отелями")