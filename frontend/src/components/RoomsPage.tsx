
import { useEffect, useState } from 'react';
import {
  findRooms,
  findRoomsForGroup,
  getFloorPlan,
  type Room,
  type FloorPlanRoom,
} from '../api';
import RoomModal from './RoomModal';
import BookingModal from './BookingModal';
import HotelFloorPlan from './HotelFloorPlan';

// Фотографии стандартных номеров отеля
const khibinyStandardImages = [
  '/images/rooms/khibiny/standard-1.jpg',
  '/images/rooms/khibiny/standard-2.jpg',
  '/images/rooms/khibiny/standard-3.jpg',
];

// Фотографии остальных номеров
const roomImages = [
  '/images/rooms/room-101-main.png',
  '/images/rooms/room-101-gallery.png',
];

// Галерея фотографий номера
function RoomPhotoGallery({
  images,
  alt,
}: {
  images: string[];
  alt: string;
}) {
  const [currentImage, setCurrentImage] = useState(0);

  const showPrevious = () => {
    setCurrentImage((current) =>
      current === 0 ? images.length - 1 : current - 1,
    );
  };

  const showNext = () => {
    setCurrentImage((current) => (current + 1) % images.length);
  };

  return (
    <div className="relative w-full h-52 bg-gray-100 group">
      <img
        src={images[currentImage]}
        alt={alt}
        className="w-full h-full object-cover"
      />

      {images.length > 1 && (
        <>
          <button
            type="button"
            onClick={showPrevious}
            aria-label="Предыдущая фотография"
            className="absolute left-3 top-1/2 -translate-y-1/2 w-9 h-9 rounded-full bg-white/90 text-navy shadow flex items-center justify-center hover:bg-white transition"
          >
            &#10094;
          </button>

          <button
            type="button"
            onClick={showNext}
            aria-label="Следующая фотография"
            className="absolute right-3 top-1/2 -translate-y-1/2 w-9 h-9 rounded-full bg-white/90 text-navy shadow flex items-center justify-center hover:bg-white transition"
          >
            &#10095;
          </button>

          <div className="absolute bottom-3 left-0 right-0 flex justify-center gap-2">
            {images.map((_, index) => (
              <button
                key={index}
                type="button"
                onClick={() => setCurrentImage(index)}
                aria-label={`Фотография ${index + 1}`}
                className={`w-2 h-2 rounded-full transition ${
                  currentImage === index
                    ? 'bg-white scale-125'
                    : 'bg-white/60 hover:bg-white'
                }`}
              />
            ))}
          </div>

          <span className="absolute top-3 right-3 px-2 py-1 rounded bg-black/50 text-white text-xs">
            {currentImage + 1} / {images.length}
          </span>
        </>
      )}
    </div>
  );
}

function guestsWord(n: number) {
  if (n === 1) return 'гость';
  if (n >= 2 && n <= 4) return 'гостя';
  return 'гостей';
}

function formatDate(value: string) {
  return new Date(`${value}T00:00`).toLocaleDateString('ru-RU');
}

// Формирование комбинаций из двух или трёх номеров одного отеля
function findRoomCombinations(rooms: Room[], guests: number): Room[][] {
  const hotels = new Map<number, Room[]>();

  rooms.forEach((room) => {
    const hotelRooms = hotels.get(room.hotel_id) ?? [];
    hotelRooms.push(room);
    hotels.set(room.hotel_id, hotelRooms);
  });

  const combinations: Room[][] = [];

  hotels.forEach((hotelRooms) => {
    function search(
      startIndex: number,
      selected: Room[],
      capacity: number,
    ) {
      if (selected.length >= 2 && capacity >= guests) {
        combinations.push([...selected]);
        return;
      }

      if (selected.length === 3) return;

      for (let i = startIndex; i < hotelRooms.length; i++) {
        const room = hotelRooms[i];

        search(
          i + 1,
          [...selected, room],
          capacity + room.capacity,
        );
      }
    }

    search(0, [], 0);
  });

  return combinations
    .sort((a, b) => {
      const costA = a.reduce(
        (sum, room) => sum + Number(room.total_cost),
        0,
      );
      const costB = b.reduce(
        (sum, room) => sum + Number(room.total_cost),
        0,
      );

      if (costA !== costB) return costA - costB;
      return a.length - b.length;
    })
    .slice(0, 5);
}

export default function RoomsPage() {
  const params = new URLSearchParams(window.location.search);

  const checkIn = params.get('checkIn') ?? '';
  const checkOut = params.get('checkOut') ?? '';
  const guests = params.get('guests') ?? '2';
  const hotelId = params.get('hotelId') ?? '';

  const datesOk = Boolean(checkIn && checkOut && checkOut > checkIn);
  const guestsCount = Number(guests);

  const [rooms, setRooms] = useState<Room[]>([]);
  const [groupOptions, setGroupOptions] = useState<Room[][]>([]);
  const [loading, setLoading] = useState(datesOk);
  const [error, setError] = useState('');
  const [groupError, setGroupError] = useState('');

  const [selectedRoom, setSelectedRoom] = useState<Room | null>(null);
  const [selectedRooms, setSelectedRooms] = useState<Room[] | null>(null);
  const [isBookingOpen, setIsBookingOpen] = useState(false);

  const [floorPlan, setFloorPlan] = useState<FloorPlanRoom[]>([]);
  const [floorPlanError, setFloorPlanError] = useState('');
  const [selectedFloor, setSelectedFloor] = useState(1);
  const [floorPlanLoading, setFloorPlanLoading] = useState(false);

  // Сначала ищем обычные номера, затем при необходимости - комбинации
  useEffect(() => {
    if (!datesOk) {
      setLoading(false);
      return;
    }

    let cancelled = false;

    async function loadRooms() {
      setLoading(true);
      setError('');
      setGroupError('');
      setRooms([]);
      setGroupOptions([]);

      try {
        const availableRooms = await findRooms({
          checkIn,
          checkOut,
          guests,
          hotelId,
        });

        if (cancelled) return;

        setRooms(availableRooms);

        // Если обычные номера найдены, групповой поиск не нужен
        if (availableRooms.length > 0 || guestsCount <= 1) {
          return;
        }

        // Ищем свободные комнаты для размещения группы
        try {
          const groupRooms = await findRoomsForGroup({
            checkIn,
            checkOut,
            hotelId,
          });

          if (cancelled) return;

          setGroupOptions(
            findRoomCombinations(groupRooms, guestsCount),
          );
        } catch (err) {
          if (cancelled) return;

          setGroupError(
            err instanceof Error
              ? err.message
              : 'Не удалось найти номера для группы',
          );
        }
      } catch (err) {
        if (cancelled) return;

        setError(
          err instanceof Error ? err.message : 'Не удалось найти номера',
        );
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    loadRooms();

    return () => {
      cancelled = true;
    };
  }, [datesOk, checkIn, checkOut, guests, hotelId, guestsCount]);

  // Загрузка планировки выбранного этажа
  useEffect(() => {
    if (!datesOk || !hotelId) {
      setFloorPlan([]);
      return;
    }

    let cancelled = false;

    setFloorPlanLoading(true);
    setFloorPlanError('');
    setFloorPlan([]);

    getFloorPlan({
      hotelId,
      floor: selectedFloor,
      checkIn,
      checkOut,
    })
      .then((result) => {
        if (!cancelled) setFloorPlan(result);
      })
      .catch((err) => {
        if (!cancelled) {
          setFloorPlanError(
            err instanceof Error
              ? err.message
              : 'Не удалось загрузить планировку',
          );
        }
      })
      .finally(() => {
        if (!cancelled) setFloorPlanLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [datesOk, hotelId, checkIn, checkOut, selectedFloor]);

  const message = datesOk ? error : 'Проверьте даты поиска.';

  function openGroupBooking(combination: Room[]) {
    setSelectedRooms(combination);
    setSelectedRoom(combination[0]);
    setIsBookingOpen(true);
  }

  function closeBooking() {
    setIsBookingOpen(false);

    if (selectedRooms) {
      setSelectedRoom(null);
      setSelectedRooms(null);
    }
  }

  return (
    <div className="wrapper pb-16">
      <a
        href="/"
        className="inline-block pt-4 pb-6 text-sm text-fjord hover:text-navy"
      >
        ← На главную
      </a>

      <h1 className="text-3xl md:text-4xl font-dela mb-3">
        Доступные номера
      </h1>

      {datesOk && (
        <p className="text-muted mb-8">
          {formatDate(checkIn)} — {formatDate(checkOut)} · {guests}{' '}
          {guestsWord(guestsCount)}
        </p>
      )}

      {loading && (
        <p className="text-muted py-8">Ищем свободные номера...</p>
      )}

      {message && (
        <div className="bg-white rounded-lg p-6 border border-line">
          <p className="text-red-600">{message}</p>
          <a
            href="/"
            className="inline-block mt-3 text-fjord hover:text-navy"
          >
            Вернуться к поиску
          </a>
        </div>
      )}

      {/* Планировка выбранного отеля */}
      {!loading && !message && hotelId && rooms.length > 0 && (
        <section className="mb-10">
          <div className="flex flex-wrap items-center justify-between gap-4 mb-5">
            <h2 className="text-2xl font-semibold text-navy">
              Планировка отеля
            </h2>

            <div className="flex gap-2">
              {[1, 2, 3].map((floor) => (
                <button
                  key={floor}
                  type="button"
                  onClick={() => setSelectedFloor(floor)}
                  aria-pressed={selectedFloor === floor}
                  className={`px-5 py-2 rounded-lg border transition ${
                    selectedFloor === floor
                      ? 'bg-navy text-white border-navy'
                      : 'bg-white text-navy border-line hover:border-fjord'
                  }`}
                >
                  {floor} этаж
                </button>
              ))}
            </div>
          </div>

          {floorPlanLoading && (
            <p className="text-muted py-4">
              Загружаем планировку...
            </p>
          )}

          {floorPlanError && (
            <p className="text-sm text-red-600 mb-5">
              {floorPlanError}
            </p>
          )}

          {!floorPlanLoading && !floorPlanError && (
            <HotelFloorPlan
              rooms={floorPlan}
              guests={guestsCount}
              availableRoomIds={rooms.map((room) => room.room_id)}
              selectedRoomId={selectedRoom?.room_id ?? null}
              onSelectRoom={(roomId) => {
                const room = rooms.find(
                  (item) => item.room_id === roomId,
                );

                if (room) {
                  setSelectedRooms(null);
                  setSelectedRoom(room);
                }
              }}
            />
          )}
        </section>
      )}

      {/* Обычные свободные номера */}
      {!loading && !message && rooms.length > 0 && (
        <>
          <p className="text-sm text-muted mb-5">
            Найдено номеров: {rooms.length}
          </p>

          <div className="grid md:grid-cols-2 gap-6">
            {rooms.map((room) => {
              const isKhibinyStandard =
                room.hotel_id === 1 && room.room_type === 'Стандарт';

              const images = isKhibinyStandard
                ? khibinyStandardImages
                : [roomImages[0]];

              return (
                <article
                  key={room.room_id}
                  className="bg-white rounded-lg overflow-hidden border border-line"
                >
                  <RoomPhotoGallery
                    images={images}
                    alt={`Номер ${room.number}`}
                  />

                  <div className="p-5">
                    <p className="text-sm text-fjord">
                      {room.hotel_name}
                    </p>

                    <h2 className="text-xl font-semibold text-navy mt-1">
                      Номер {room.number}, {room.room_type}
                    </h2>

                    <p className="text-sm text-muted mt-2">
                      До {room.capacity} гостей · {room.floor} этаж
                    </p>

                    {room.equipment && (
                      <p className="text-sm text-muted mt-1">
                        {room.equipment}
                      </p>
                    )}

                    <div className="mt-4 pt-4 border-t border-line flex items-end justify-between gap-4">
                      <div>
                        <p className="text-2xl font-semibold text-fjord">
                          {Number(room.total_cost).toLocaleString('ru-RU')} ₽
                        </p>
                        <p className="text-xs text-muted mt-1">
                          за весь период
                        </p>
                      </div>

                      <button
                        type="button"
                        onClick={() => {
                          setSelectedRooms(null);
                          setSelectedRoom(room);
                        }}
                        className="px-5 py-2.5 rounded-lg bg-navy text-white text-sm hover:bg-fjord"
                      >
                        Подробнее
                      </button>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        </>
      )}

      {/* Предложения для группового размещения */}
      {!loading &&
        !message &&
        rooms.length === 0 &&
        groupOptions.length > 0 && (
          <section className="mb-8">
            <div className="bg-white rounded-xl border border-line p-6 mb-6">
              <h2 className="text-xl font-semibold text-navy mb-2">
                На {guests} {guestsWord(guestsCount)} нет одного свободного номера
              </h2>

              <p className="text-muted">
                Но вы можете разместиться в нескольких номерах одного отеля.
                Выберите подходящий вариант:
              </p>
            </div>

            <div className="space-y-5">
              {groupOptions.map((combination, index) => {
                const totalCost = combination.reduce(
                  (sum, room) => sum + Number(room.total_cost),
                  0,
                );

                const totalCapacity = combination.reduce(
                  (sum, room) => sum + room.capacity,
                  0,
                );

                return (
                  <article
                    key={combination.map((room) => room.room_id).join('-')}
                    className="bg-white rounded-xl border border-line p-5 md:p-6"
                  >
                    <div className="flex flex-wrap justify-between items-start gap-3 mb-4">
                      <div>
                        <p className="text-sm text-fjord mb-1">
                          {combination[0].hotel_name}
                        </p>

                        <h3 className="text-xl font-semibold text-navy">
                          Вариант {index + 1}
                        </h3>

                        <p className="text-sm text-muted mt-1">
                          {combination.length} номера · до {totalCapacity} гостей
                        </p>
                      </div>

                      <p className="text-2xl font-semibold text-fjord">
                        {totalCost.toLocaleString('ru-RU')} ₽
                      </p>
                    </div>

                    <div className="grid md:grid-cols-2 gap-4 mb-5">
                      {combination.map((room) => {
                        const isKhibinyStandard =
                          room.hotel_id === 1 && room.room_type === 'Стандарт';

                        const images = isKhibinyStandard
                          ? khibinyStandardImages
                          : [roomImages[0]];

                        return (
                          <div
                            key={room.room_id}
                            className="border border-line rounded-lg overflow-hidden"
                          >
                            <RoomPhotoGallery
                              images={images}
                              alt={`Номер ${room.number}`}
                            />

                            <div className="p-4">
                              <p className="font-medium text-navy">
                                № {room.number} - {room.room_type}
                              </p>

                              <p className="text-sm text-muted mt-1">
                                До {room.capacity} гостей · {room.floor} этаж
                              </p>

                              {room.equipment && (
                                <p className="text-sm text-muted mt-1">
                                  {room.equipment}
                                </p>
                              )}

                              <p className="font-semibold text-fjord mt-3">
                                {Number(room.total_cost).toLocaleString('ru-RU')} ₽
                              </p>
                            </div>
                          </div>
                        );
                      })}
                    </div>

                    <button
                      type="button"
                      onClick={() => openGroupBooking(combination)}
                      className="w-full sm:w-auto px-6 py-3 rounded-lg bg-navy text-white hover:bg-fjord transition-colors font-medium"
                    >
                      Выбрать эти номера
                    </button>
                  </article>
                );
              })}
            </div>
          </section>
        )}

      {/* Если не найдено ни обычных номеров, ни комбинаций */}
      {!loading &&
        !message &&
        rooms.length === 0 &&
        groupOptions.length === 0 && (
          <div className="bg-white rounded-lg p-6 border border-line mb-6">
            <h2 className="text-xl font-semibold text-navy mb-2">
              Свободных номеров не найдено
            </h2>

            <p className="text-muted">
              {groupError
                ? 'Не удалось подобрать номера для группы. Попробуйте изменить даты или выбрать другой отель.'
                : 'Попробуйте изменить даты, число гостей или выбрать другой отель.'}
            </p>

            {groupError && (
              <p className="text-sm text-red-600 mt-3">
                {groupError}
              </p>
            )}
          </div>
        )}

      {/* Окно с подробностями обычного номера */}
      {selectedRoom && !isBookingOpen && (
        <RoomModal
          room={selectedRoom}
          onClose={() => setSelectedRoom(null)}
          onBook={() => setIsBookingOpen(true)}
        />
      )}

      {/* Окно бронирования одного или нескольких номеров */}
      {selectedRoom && isBookingOpen && (
        <BookingModal
          room={selectedRoom}
          selectedRooms={selectedRooms ?? undefined}
          checkIn={checkIn}
          checkOut={checkOut}
          guests={guests}
          onClose={closeBooking}
        />
      )}
    </div>
  );
}
