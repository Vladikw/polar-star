import { useEffect, useState, type FormEvent } from 'react';
import { findRooms, getHotels, type Hotel, type Room } from '../api';

// формат ГГГГ-ММ-ДД в местном времени, как нужно для <input type="date">
const toDateString = (d: Date) => d.toLocaleDateString('sv-SE');
const today = new Date();
const tomorrow = new Date(today.getTime() + 24 * 60 * 60 * 1000);

export default function BookingForm() {
  const [hotels, setHotels] = useState<Hotel[]>([]);
  const [hotel, setHotel] = useState('');
  const [guests, setGuests] = useState('2');
  const [checkIn, setCheckIn] = useState(toDateString(today));
  const [checkOut, setCheckOut] = useState(toDateString(tomorrow));

  const [rooms, setRooms] = useState<Room[] | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    getHotels().then(setHotels).catch(() => setHotels([]));
  }, []);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError('');
    try {
      setRooms(await findRooms({ checkIn, checkOut, guests, hotelId: hotel }));
    } catch (err) {
      setRooms(null);
      setError(err instanceof Error ? err.message : 'Ошибка');
    }
  }

  const inputClass =
    'w-full h-12 bg-mist border border-line/40 rounded-lg px-4 text-navy focus:outline-none focus:bg-white focus:border-fjord';
  const labelClass = 'block text-xs uppercase font-semibold text-fjord mb-1.5';

  return (
    <section className="relative z-20 max-w-7xl mx-auto px-6 md:px-12 -mt-20" id="booking">
      <div className="bg-white rounded-2xl p-8 md:p-10 card-shadow">
        <div className="mb-6 flex items-center justify-between">
          <h2 className="text-2xl font-semibold text-navy font-dela">Найдите подходящий номер</h2>
          <span className="hidden md:block text-xs uppercase tracking-wider text-fjord">
            Прямое бронирование гарантирует лучшую цену
          </span>
        </div>

        <form className="space-y-6" onSubmit={handleSubmit}>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <div>
              <label htmlFor="hotel" className={labelClass}>Отель</label>
              <select id="hotel" className={inputClass} value={hotel} onChange={(e) => setHotel(e.target.value)}>
                <option value="">Любой отель</option>
                {hotels.map((h) => (
                  <option key={h.id} value={h.id}>
                    {h.name}{h.place && ` (${h.place})`}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="guests" className={labelClass}>Гости</label>
              <select id="guests" className={inputClass} value={guests} onChange={(e) => setGuests(e.target.value)}>
                <option value="1">1 гость</option>
                <option value="2">2 гостя</option>
                <option value="3">3 гостя</option>
                <option value="4">4 гостя</option>
              </select>
            </div>

            <div>
              <label htmlFor="checkin" className={labelClass}>Заезд</label>
              <input id="checkin" type="date" className={inputClass} value={checkIn} onChange={(e) => setCheckIn(e.target.value)} />
            </div>

            <div>
              <label htmlFor="checkout" className={labelClass}>Выезд</label>
              <input id="checkout" type="date" className={inputClass} value={checkOut} onChange={(e) => setCheckOut(e.target.value)} />
            </div>
          </div>

          <button
            type="submit"
            className="w-full h-12 bg-navy hover:bg-navy/90 text-white rounded-lg flex items-center justify-center gap-2 font-dela"
          >
            <span className="material-symbols-outlined">search</span>
            Найти номер
          </button>
        </form>

        {error && <p className="text-red-600 mt-6">{error}</p>}

        {rooms && (
          <div className="mt-8 space-y-3">
            {rooms.length === 0 && <p className="text-muted">На эти даты свободных номеров нет.</p>}
            {rooms.map((room) => (
              <div key={room.room_id} className="flex items-center justify-between border border-line/40 rounded-lg p-4">
                <div>
                  <p className="font-semibold text-navy">
                    {room.hotel_name}, номер {room.number} ({room.room_type})
                  </p>
                  <p className="text-sm text-muted">
                    до {room.capacity} гостей · {room.floor} этаж
                    {room.equipment && ` · ${room.equipment}`}
                  </p>
                </div>
                <span className="font-medium text-fjord">
                  {Number(room.total_cost).toLocaleString('ru-RU')} ₽
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}