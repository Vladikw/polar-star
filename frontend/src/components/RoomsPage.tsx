import { useEffect, useState } from 'react';
import { findRooms, type Room } from '../api';
import RoomModal from './RoomModal';
import BookingModal from './BookingModal';

// временная заглушка, пока у номеров нет своих фото
const roomImages = [
  '/images/rooms/room-101-main.png',
  '/images/rooms/room-101-gallery.png',
];

function guestsWord(n: number) {
  if (n === 1) return 'гость';
  if (n >= 2 && n <= 4) return 'гостя';
  return 'гостей';
}

function formatDate(value: string) {
  return new Date(`${value}T00:00`).toLocaleDateString('ru-RU');
}

export default function RoomsPage() {
  const params = new URLSearchParams(window.location.search);

  const checkIn = params.get('checkIn') ?? '';
  const checkOut = params.get('checkOut') ?? '';
  const guests = params.get('guests') ?? '2';
  const hotelId = params.get('hotelId') ?? '';

  const datesOk = Boolean(checkIn && checkOut && checkOut > checkIn);

  const [rooms, setRooms] = useState<Room[]>([]);
  const [loading, setLoading] = useState(datesOk);
  const [error, setError] = useState('');
  const [selectedRoom, setSelectedRoom] = useState<Room | null>(null);
  const [isBookingOpen, setIsBookingOpen] = useState(false);

  useEffect(() => {
    if (!datesOk) return;

    findRooms({ checkIn, checkOut, guests, hotelId })
      .then(setRooms)
      .catch((err) => {
        setError(err instanceof Error ? err.message : 'Не удалось найти номера');
      })
      .finally(() => setLoading(false));
  }, [datesOk, checkIn, checkOut, guests, hotelId]);

  function goToBooking() {
    if (!selectedRoom) return;

    const bookingParams = new URLSearchParams({
      roomId: String(selectedRoom.room_id),
      checkIn,
      checkOut,
      guests,
    });

    window.location.href = `/booking?${bookingParams.toString()}`;
  }

  const message = datesOk ? error : 'Проверьте даты поиска.';

  return (
    <div className="wrapper pb-16">
      <a href="/" className="inline-block pt-4 pb-6 text-sm text-fjord hover:text-navy">
        ← На главную
      </a>

      <h1 className="text-3xl md:text-4xl font-dela mb-3">Доступные номера</h1>

      {datesOk && (
        <p className="text-muted mb-8">
          {formatDate(checkIn)} — {formatDate(checkOut)} · {guests} {guestsWord(Number(guests))}
        </p>
      )}

      {loading && <p className="text-muted py-8">Ищем свободные номера...</p>}

      {message && (
        <div className="bg-white rounded-lg p-6 border border-line">
          <p className="text-red-600">{message}</p>
          <a href="/" className="inline-block mt-3 text-fjord hover:text-navy">
            Вернуться к поиску
          </a>
        </div>
      )}

      {!loading && !message && rooms.length === 0 && (
        <div className="bg-white rounded-lg p-6 border border-line">
          <h2 className="text-xl font-semibold text-navy mb-2">Свободных номеров не найдено</h2>
          <p className="text-muted">
            Попробуйте изменить даты, число гостей или выбрать другой отель.
          </p>
        </div>
      )}

      {!loading && !message && rooms.length > 0 && (
        <>
          <p className="text-sm text-muted mb-5">Найдено номеров: {rooms.length}</p>

          <div className="grid md:grid-cols-2 gap-6">
            {rooms.map((room) => (
              <article
                key={room.room_id}
                className="bg-white rounded-lg overflow-hidden border border-line"
              >
                <img
                  src={roomImages[0]}
                  alt={`Номер ${room.number}`}
                  className="w-full h-52 object-cover"
                />

                <div className="p-5">
                  <p className="text-sm text-fjord">{room.hotel_name}</p>
                  <h2 className="text-xl font-semibold text-navy mt-1">
                    Номер {room.number}, {room.room_type}
                  </h2>

                  <p className="text-sm text-muted mt-2">
                    До {room.capacity} гостей · {room.floor} этаж
                  </p>
                  {room.equipment && (
                    <p className="text-sm text-muted mt-1">{room.equipment}</p>
                  )}

                  <div className="mt-4 pt-4 border-t border-line flex items-end justify-between gap-4">
                    <div>
                      <p className="text-2xl font-semibold text-fjord">
                        {Number(room.total_cost).toLocaleString('ru-RU')} ₽
                      </p>
                      <p className="text-xs text-muted mt-1">за весь период</p>
                    </div>

                    <button
                      type="button"
                      onClick={() => setSelectedRoom(room)}
                      className="px-5 py-2.5 rounded-lg bg-navy text-white text-sm hover:bg-fjord"
                    >
                      Подробнее
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
        </>
      )}

      {selectedRoom && !isBookingOpen && (
  <RoomModal
    room={selectedRoom}
    onClose={() => setSelectedRoom(null)}
    onBook={() => setIsBookingOpen(true)}
  />
)}

    {selectedRoom && isBookingOpen && (
      <BookingModal
        room={selectedRoom}
        checkIn={checkIn}
        checkOut={checkOut}
        guests={guests}
        onClose={() => setIsBookingOpen(false)}
      />
    )}
    </div>
  );
}