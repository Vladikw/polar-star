import { useEffect, useState, type FormEvent } from 'react';
import { getHotels, type Hotel } from '../api';

const toDateString = (d: Date) => d.toLocaleDateString('sv-SE');

const today = new Date();
const tomorrow = new Date(today.getTime() + 24 * 60 * 60 * 1000);

type Props = {
  compact?: boolean;
};

export default function BookingForm({ compact = false }: Props) {
  const params = new URLSearchParams(window.location.search);

  const [hotels, setHotels] = useState<Hotel[]>([]);
  const [hotel, setHotel] = useState(params.get('hotelId') ?? '');
  const [guests, setGuests] = useState(params.get('guests') ?? '2');
  const [checkIn, setCheckIn] = useState(
    params.get('checkIn') ?? toDateString(today),
  );
  const [checkOut, setCheckOut] = useState(
    params.get('checkOut') ?? toDateString(tomorrow),
  );
  const [error, setError] = useState('');

  useEffect(() => {
    getHotels().then(setHotels).catch(() => setHotels([]));
  }, []);

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError('');

    if (checkOut <= checkIn) {
      setError('Дата выезда должна быть позже даты заезда.');
      return;
    }

    const searchParams = new URLSearchParams({
      checkIn,
      checkOut,
      guests,
      hotelId: hotel,
    });

    window.location.href = `/rooms?${searchParams.toString()}`;
  }

  const inputClass =
    'w-full h-12 bg-mist border border-line/40 rounded-lg px-4 text-navy focus:outline-none focus:bg-white focus:border-fjord';

  const selectClass = `${inputClass} appearance-none pr-10`;

  const labelClass =
    'block text-xs uppercase font-semibold text-fjord mb-1.5';

  return (
    <section
      className={
        compact
          ? 'max-w-7xl mx-auto px-6 md:px-12 py-8'
          : 'relative z-20 max-w-7xl mx-auto px-6 md:px-12 -mt-20'
      }
      id="booking"
    >
      <div className="bg-white rounded-2xl p-6 md:p-8 card-shadow">
        <div className="mb-6">
          <h2 className="text-xl md:text-2xl font-semibold text-navy font-dela">
            Найдите подходящий номер
          </h2>

          {!compact && (
            <p className="text-xs uppercase tracking-wider text-fjord mt-2">
              Прямое бронирование гарантирует лучшую цену
            </p>
          )}
        </div>

        <form className="space-y-5" onSubmit={handleSubmit}>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <div>
              <label htmlFor="hotel" className={labelClass}>
                Отель
              </label>

              <div className="relative">
                <select
                  id="hotel"
                  className={selectClass}
                  value={hotel}
                  onChange={(e) => setHotel(e.target.value)}
                >
                  <option value="">Любой отель</option>
                  {hotels.map((h) => (
                    <option key={h.id} value={h.id}>
                      {h.name}{h.place && ` (${h.place})`}
                    </option>
                  ))}
                </select>

                <span className="material-symbols-outlined pointer-events-none absolute right-4 top-1/2 -translate-y-1/2 text-muted">
                  expand_more
                </span>
              </div>
            </div>

            <div>
              <label htmlFor="guests" className={labelClass}>
                Гости
              </label>

              <div className="relative">
                <select
                  id="guests"
                  className={selectClass}
                  value={guests}
                  onChange={(e) => setGuests(e.target.value)}
                >
                  <option value="1">1 гость</option>
                  <option value="2">2 гостя</option>
                  <option value="3">3 гостя</option>
                  <option value="4">4 гостя</option>
                </select>

                <span className="material-symbols-outlined pointer-events-none absolute right-4 top-1/2 -translate-y-1/2 text-muted">
                  expand_more
                </span>
              </div>
            </div>

            <div>
              <label htmlFor="checkin" className={labelClass}>
                Заезд
              </label>
              <input
                id="checkin"
                type="date"
                min={toDateString(today)}
                className={inputClass}
                value={checkIn}
                onChange={(e) => setCheckIn(e.target.value)}
                required
              />
            </div>

            <div>
              <label htmlFor="checkout" className={labelClass}>
                Выезд
              </label>
              <input
                id="checkout"
                type="date"
                min={checkIn}
                className={inputClass}
                value={checkOut}
                onChange={(e) => setCheckOut(e.target.value)}
                required
              />
            </div>
          </div>

          {error && <p className="text-red-600 text-sm">{error}</p>}

          <button
            type="submit"
            className="w-full h-12 bg-navy hover:bg-fjord text-white rounded-lg flex items-center justify-center gap-2 font-semibold transition-colors"
          >
            <span className="material-symbols-outlined">search</span>
            Найти номер
          </button>
        </form>
      </div>
    </section>
  );
} 