import { useEffect, useRef, useState, type FormEvent } from 'react';
import {
  createBooking,
  payBooking,
  type Booking,
  type Room,
} from '../api';

type Props = {
  room: Room;
  selectedRooms?: Room[];
  checkIn: string;
  checkOut: string;
  guests: string;
  onClose: () => void;
};

function formatDate(value: string) {
  return new Date(`${value}T00:00:00`).toLocaleDateString('ru-RU');
}

export default function BookingModal({
  room,
  selectedRooms,
  checkIn,
  checkOut,
  guests,
  onClose,
}: Props) {
  const bookedRooms = selectedRooms?.length ? selectedRooms : [room];

  const totalCost = bookedRooms.reduce(
    (sum, item) => sum + Number(item.total_cost),
    0,
  );

  const [lastName, setLastName] = useState('');
  const [firstName, setFirstName] = useState('');
  const [middleName, setMiddleName] = useState('');
  const [phone, setPhone] = useState('');
  const [email, setEmail] = useState('');
  const [consent, setConsent] = useState(false);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [booking, setBooking] = useState<Booking | null>(null);

  const [paymentLoading, setPaymentLoading] = useState(false);
  const [paymentError, setPaymentError] = useState('');
  const [paid, setPaid] = useState(false);
  const [expired, setExpired] = useState(false);
  const [secondsLeft, setSecondsLeft] = useState(900);

  const expiryHandled = useRef(false);

  useEffect(() => {
    if (!booking || paid || expired) return;

    const expiresAt = Date.now() + 15 * 60 * 1000;

    function updateTimer() {
      const remaining = Math.max(
        0,
        Math.ceil((expiresAt - Date.now()) / 1000),
      );

      setSecondsLeft(remaining);

      if (remaining === 0 && !expiryHandled.current) {
        expiryHandled.current = true;
        setExpired(true);
        payBooking(booking!.id).catch(() => {});
      }
    }

    updateTimer();

    const interval = setInterval(updateTimer, 1000);

    return () => clearInterval(interval);
  }, [booking, paid, expired]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');
    setLoading(true);

    try {
      const result = await createBooking({
        room_ids: bookedRooms.map((item) => item.room_id),
        check_in: checkIn,
        check_out: checkOut,
        guests_count: Number(guests),
        guest: {
          last_name: lastName.trim(),
          first_name: firstName.trim(),
          middle_name: middleName.trim() || null,
          phone: phone.trim(),
          email: email.trim() || null,
          consent_pd: true,
        },
      });

      setBooking(result);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Не удалось создать бронирование. Попробуйте ещё раз.',
      );
    } finally {
      setLoading(false);
    }
  }

  async function handlePay() {
    if (!booking || paymentLoading || expired) return;

    setPaymentError('');
    setPaymentLoading(true);

    try {
      await new Promise((resolve) => setTimeout(resolve, 1200));

      const result = await payBooking(booking.id);

      if (result.expired) {
        setExpired(true);
        return;
      }

      if (result.success) {
        setPaid(true);
        setBooking({
          ...booking,
          status: 'Подтверждено',
        });
      } else {
        setPaymentError('Не удалось выполнить оплату. Попробуйте ещё раз.');
      }
    } catch (err) {
      setPaymentError(
        err instanceof Error
          ? err.message
          : 'Ошибка оплаты. Попробуйте ещё раз.',
      );
    } finally {
      setPaymentLoading(false);
    }
  }

  const inputClass =
    'w-full h-12 bg-mist border border-line/50 rounded-lg px-4 text-navy focus:outline-none focus:bg-white focus:border-fjord';

  const labelClass =
    'block text-sm font-medium text-navy mb-1.5';

  const timer = `${Math.floor(secondsLeft / 60)
    .toString()
    .padStart(2, '0')}:${(secondsLeft % 60)
    .toString()
    .padStart(2, '0')}`;

  return (
    <div
      className="fixed inset-0 z-[60] bg-navy/70 flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Бронирование номера"
        className="bg-white rounded-2xl w-full max-w-2xl max-h-[90vh] overflow-y-auto"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex items-center justify-between p-5 border-b border-line/40">
          <h2 className="text-xl font-semibold text-navy">
            {paid
              ? 'Бронирование подтверждено'
              : expired
                ? 'Время бронирования истекло'
                : booking
                  ? 'Оплата бронирования'
                  : bookedRooms.length > 1
                    ? 'Бронирование нескольких номеров'
                    : 'Бронирование номера'}
          </h2>

          <button
            type="button"
            onClick={onClose}
            aria-label="Закрыть"
            className="text-muted hover:text-navy"
          >
            <span className="material-symbols-outlined">close</span>
          </button>
        </div>

        <div className="p-5 md:p-7">
          {booking && paid ? (
            <div className="text-center py-6">
              <div className="w-16 h-16 rounded-full bg-glow/20 text-fjord flex items-center justify-center mx-auto mb-5">
                <span className="material-symbols-outlined text-4xl">
                  check_circle
                </span>
              </div>

              <h3 className="text-2xl font-semibold text-navy mb-2">
                Готово!
              </h3>

              <p className="text-muted mb-6">
                Оплата прошла успешно. Ваше бронирование подтверждено.
              </p>

              <div className="bg-mist rounded-xl p-5 text-left space-y-3">
                <div className="flex justify-between gap-4">
                  <span className="text-muted">Номер бронирования</span>
                  <span className="font-semibold text-navy">
                    {booking.number}
                  </span>
                </div>

                <div>
                  <span className="text-muted">Забронированные номера</span>
                  <div className="font-medium text-navy mt-1">
                    {bookedRooms.map((item) => (
                      <div key={item.room_id}>
                        № {item.number} - {item.room_type}
                      </div>
                    ))}
                  </div>
                </div>

                <div className="flex justify-between gap-4">
                  <span className="text-muted">Заезд</span>
                  <span className="font-medium text-navy">
                    {formatDate(checkIn)}
                  </span>
                </div>

                <div className="flex justify-between gap-4">
                  <span className="text-muted">Выезд</span>
                  <span className="font-medium text-navy">
                    {formatDate(checkOut)}
                  </span>
                </div>

                <div className="flex justify-between gap-4 pt-3 border-t border-line/50">
                  <span className="text-muted">Стоимость</span>
                  <span className="text-xl font-semibold text-fjord">
                    {Number(booking.total_cost).toLocaleString('ru-RU')} ₽
                  </span>
                </div>

                <div className="flex justify-between gap-4">
                  <span className="text-muted">Статус</span>
                  <span className="font-medium text-fjord">
                    {booking.status}
                  </span>
                </div>
              </div>

              <button
                type="button"
                onClick={onClose}
                className="w-full mt-6 h-12 bg-navy hover:bg-fjord text-white rounded-lg font-semibold transition-colors"
              >
                Закрыть
              </button>
            </div>
          ) : expired ? (
            <div className="text-center py-8">
              <div className="w-16 h-16 rounded-full bg-red-50 text-red-500 flex items-center justify-center mx-auto mb-5">
                <span className="material-symbols-outlined text-4xl">
                  schedule
                </span>
              </div>

              <h3 className="text-2xl font-semibold text-navy mb-2">
                Время вышло
              </h3>

              <p className="text-muted mb-6">
                Вы не успели оплатить бронирование за 15 минут.
                Бронирование отменено, номера снова доступны для других гостей.
              </p>

              <button
                type="button"
                onClick={onClose}
                className="w-full h-12 bg-navy hover:bg-fjord text-white rounded-lg font-semibold transition-colors"
              >
                Закрыть
              </button>
            </div>
          ) : booking ? (
            <div className="py-4">
              <div className="bg-mist rounded-xl p-5 mb-6 space-y-3">
                <div className="flex justify-between gap-4">
                  <span className="text-muted">Номер бронирования</span>
                  <span className="font-semibold text-navy">
                    {booking.number}
                  </span>
                </div>

                <div>
                  <span className="text-muted">Забронированные номера</span>
                  <div className="font-medium text-navy mt-1">
                    {bookedRooms.map((item) => (
                      <div key={item.room_id}>
                        № {item.number} - {item.room_type}
                      </div>
                    ))}
                  </div>
                </div>

                <div className="flex justify-between gap-4">
                  <span className="text-muted">Стоимость</span>
                  <span className="text-xl font-semibold text-fjord">
                    {Number(booking.total_cost).toLocaleString('ru-RU')} ₽
                  </span>
                </div>
              </div>

              <div className="text-center mb-6">
                <p className="text-sm text-muted mb-2">
                  Завершите оплату в течение
                </p>

                <p className="text-4xl font-semibold text-navy tabular-nums">
                  {timer}
                </p>

                <p className="text-xs text-muted mt-2">
                  После окончания времени бронирование будет отменено.
                </p>
              </div>

              {paymentError && (
                <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-sm text-red-700 mb-4">
                  {paymentError}
                </div>
              )}

              <button
                type="button"
                onClick={handlePay}
                disabled={paymentLoading || expired || secondsLeft === 0}
                className="w-full h-12 bg-navy hover:bg-fjord disabled:opacity-50 disabled:cursor-not-allowed text-white rounded-lg font-semibold transition-colors flex items-center justify-center gap-2"
              >
                {paymentLoading ? (
                  <>
                    <span className="material-symbols-outlined animate-spin">
                      progress_activity
                    </span>
                    Оплачиваем...
                  </>
                ) : (
                  'Оплатить'
                )}
              </button>
            </div>
          ) : (
            <>
              <div className="bg-mist rounded-xl p-4 mb-6">
                <p className="text-xs uppercase tracking-wider text-fjord mb-1">
                  {room.hotel_name}
                </p>

                <div className="flex justify-between items-start gap-4">
                  <div>
                    <h3 className="font-semibold text-navy">
                      {bookedRooms.length > 1
                        ? 'Выбранные номера'
                        : `Номер ${room.number}, ${room.room_type}`}
                    </h3>

                    {bookedRooms.length > 1 && (
                      <div className="mt-2 space-y-1">
                        {bookedRooms.map((item) => (
                          <p
                            key={item.room_id}
                            className="text-sm text-navy"
                          >
                            № {item.number} - {item.room_type} ({item.capacity} мест)
                          </p>
                        ))}
                      </div>
                    )}

                    <p className="text-sm text-muted mt-2">
                      {formatDate(checkIn)} — {formatDate(checkOut)}
                    </p>

                    <p className="text-sm text-muted">
                      {guests} гостей
                    </p>
                  </div>

                  <p className="text-lg font-semibold text-fjord whitespace-nowrap">
                    {totalCost.toLocaleString('ru-RU')} ₽
                  </p>
                </div>
              </div>

              <form onSubmit={handleSubmit} className="space-y-4">
                <h3 className="font-semibold text-navy">
                  Данные гостя
                </h3>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label htmlFor="booking-last-name" className={labelClass}>
                      Фамилия *
                    </label>
                    <input
                      id="booking-last-name"
                      className={inputClass}
                      value={lastName}
                      onChange={(e) => setLastName(e.target.value)}
                      autoComplete="family-name"
                      required
                    />
                  </div>

                  <div>
                    <label htmlFor="booking-first-name" className={labelClass}>
                      Имя *
                    </label>
                    <input
                      id="booking-first-name"
                      className={inputClass}
                      value={firstName}
                      onChange={(e) => setFirstName(e.target.value)}
                      autoComplete="given-name"
                      required
                    />
                  </div>
                </div>

                <div>
                  <label htmlFor="booking-middle-name" className={labelClass}>
                    Отчество
                  </label>
                  <input
                    id="booking-middle-name"
                    className={inputClass}
                    value={middleName}
                    onChange={(e) => setMiddleName(e.target.value)}
                    autoComplete="additional-name"
                  />
                </div>

                <div>
                  <label htmlFor="booking-phone" className={labelClass}>
                    Телефон *
                  </label>
                  <input
                    id="booking-phone"
                    type="tel"
                    className={inputClass}
                    placeholder="+7 (___) ___-__-__"
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    autoComplete="tel"
                    required
                  />
                </div>

                <div>
                  <label htmlFor="booking-email" className={labelClass}>
                    Электронная почта
                  </label>
                  <input
                    id="booking-email"
                    type="email"
                    className={inputClass}
                    placeholder="example@mail.ru"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    autoComplete="email"
                  />
                </div>

                <label className="flex items-start gap-3 text-sm text-muted cursor-pointer">
                  <input
                    type="checkbox"
                    checked={consent}
                    onChange={(e) => setConsent(e.target.checked)}
                    required
                    className="mt-1 accent-fjord"
                  />
                  <span>
                    Я согласен(на) на обработку персональных данных *
                  </span>
                </label>

                {error && (
                  <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-sm text-red-700">
                    {error}
                  </div>
                )}

                <button
                  type="submit"
                  disabled={loading || !consent}
                  className="w-full h-12 bg-navy hover:bg-fjord disabled:opacity-50 disabled:cursor-not-allowed text-white rounded-lg font-semibold transition-colors"
                >
                  {loading ? 'Отправляем...' : 'Подтвердить бронирование'}
                </button>
              </form>
            </>
          )}
        </div>
      </div>
    </div>
  );
}