import { useEffect, useState } from 'react';
import type { Room } from '../api';

type RoomModalProps = {
  room: Room;
  onClose: () => void;
  onBook: () => void;
};

const defaultRoomImages = [
  '/images/rooms/room-101-main.png',
  '/images/rooms/room-101-gallery.png',
];

const khibinyStandardImages = [
  '/images/rooms/khibiny/standard-1.jpg',
  '/images/rooms/khibiny/standard-2.jpg',
  '/images/rooms/khibiny/standard-3.jpg',
];

export default function RoomModal({
  room,
  onClose,
  onBook,
}: RoomModalProps) {
  const isKhibinyStandard =
    room.hotel_id === 1 && room.room_type === 'Стандарт';

  const roomImages = isKhibinyStandard
    ? khibinyStandardImages
    : defaultRoomImages;

  const [activeImage, setActiveImage] = useState(0);
  const [activeTab, setActiveTab] = useState<'photos' | 'plan'>('photos');

  useEffect(() => {
    setActiveImage(0);
    setActiveTab('photos');
  }, [room.room_id]);

  function changeImage(direction: number) {
    setActiveImage(
      (current) =>
        (current + direction + roomImages.length) % roomImages.length,
    );
  }

  return (
    <div
      className="fixed inset-0 z-50 bg-navy/70 flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label={`Информация о номере ${room.number}`}
        className="bg-white rounded-2xl w-full max-w-4xl max-h-[90vh] overflow-y-auto"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex items-center justify-between p-5 border-b border-line/40">
          <h2 className="text-xl font-semibold text-navy">
            Номер {room.number}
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

        <div className="p-5">
          <div className="flex gap-3 mb-5 border-b border-line/40">
            <button
              type="button"
              onClick={() => setActiveTab('photos')}
              className={`pb-3 px-2 text-sm font-medium border-b-2 transition-colors ${
                activeTab === 'photos'
                  ? 'border-fjord text-navy'
                  : 'border-transparent text-muted hover:text-navy'
              }`}
            >
              Фотографии
            </button>

            <button
              type="button"
              onClick={() => setActiveTab('plan')}
              className={`pb-3 px-2 text-sm font-medium border-b-2 transition-colors ${
                activeTab === 'plan'
                  ? 'border-fjord text-navy'
                  : 'border-transparent text-muted hover:text-navy'
              }`}
            >
              2D-план
            </button>
          </div>

          {activeTab === 'photos' ? (
            <>
              <div className="relative bg-mist rounded-xl overflow-hidden">
                <img
                  src={roomImages[activeImage]}
                  alt={`Фотография номера ${room.number}`}
                  className="w-full h-64 md:h-96 object-cover"
                />

                {roomImages.length > 1 && (
                  <>
                    <button
                      type="button"
                      onClick={() => changeImage(-1)}
                      aria-label="Предыдущее фото"
                      className="absolute left-3 top-1/2 -translate-y-1/2 w-10 h-10 rounded-full bg-white/90 text-navy"
                    >
                      <span className="material-symbols-outlined">
                        chevron_left
                      </span>
                    </button>

                    <button
                      type="button"
                      onClick={() => changeImage(1)}
                      aria-label="Следующее фото"
                      className="absolute right-3 top-1/2 -translate-y-1/2 w-10 h-10 rounded-full bg-white/90 text-navy"
                    >
                      <span className="material-symbols-outlined">
                        chevron_right
                      </span>
                    </button>

                    <span className="absolute bottom-3 right-3 bg-navy/80 text-white text-xs px-3 py-1 rounded-full">
                      {activeImage + 1} / {roomImages.length}
                    </span>
                  </>
                )}
              </div>

              {roomImages.length > 1 && (
                <div className="flex gap-3 mt-3">
                  {roomImages.map((image, index) => (
                    <button
                      key={image}
                      type="button"
                      onClick={() => setActiveImage(index)}
                      aria-label={`Открыть фотографию ${index + 1}`}
                      className={`w-24 h-16 rounded-lg overflow-hidden border-2 ${
                        activeImage === index
                          ? 'border-fjord'
                          : 'border-transparent'
                      }`}
                    >
                      <img
                        src={image}
                        alt={`Миниатюра ${index + 1}`}
                        className="w-full h-full object-cover"
                      />
                    </button>
                  ))}
                </div>
              )}
            </>
          ) : (
            <div className="bg-mist rounded-xl p-5 md:p-8">
              <p className="text-sm text-muted mb-4 text-center">
                Предварительная схема номера
              </p>

              <div className="max-w-md mx-auto aspect-[4/3] bg-white border-4 border-navy rounded-lg p-3 grid grid-cols-3 grid-rows-3 gap-2">
                <div className="col-span-2 row-span-2 border-2 border-fjord rounded-lg flex flex-col items-center justify-center bg-snow">
                  <span className="material-symbols-outlined text-4xl text-fjord">
                    king_bed
                  </span>
                  <span className="text-xs text-navy font-medium">
                    Кровать
                  </span>
                </div>

                <div className="border-2 border-line rounded-lg flex flex-col items-center justify-center">
                  <span className="material-symbols-outlined text-2xl text-fjord">
                    wardrobe
                  </span>
                  <span className="text-xs text-navy">Шкаф</span>
                </div>

                <div className="border-2 border-line rounded-lg flex flex-col items-center justify-center">
                  <span className="material-symbols-outlined text-2xl text-fjord">
                    desk
                  </span>
                  <span className="text-xs text-navy">Стол</span>
                </div>

                <div className="border-2 border-line rounded-lg flex flex-col items-center justify-center">
                  <span className="material-symbols-outlined text-2xl text-fjord">
                    bathtub
                  </span>
                  <span className="text-xs text-navy">Ванная</span>
                </div>
              </div>

              <p className="text-xs text-muted text-center mt-4">
                Схема носит демонстрационный характер и не отражает точные
                размеры и планировку номера.
              </p>
            </div>
          )}

          <div className="mt-6">
            <p className="text-xs uppercase tracking-wider text-fjord mb-2">
              {room.hotel_name}
            </p>

            <h3 className="text-2xl font-semibold text-navy">
              {room.room_type}
            </h3>

            <div className="grid grid-cols-2 md:grid-cols-3 gap-4 mt-5 text-sm">
              <div>
                <p className="text-muted">Вместимость</p>
                <p className="font-medium text-navy">
                  До {room.capacity} гостей
                </p>
              </div>

              <div>
                <p className="text-muted">Этаж</p>
                <p className="font-medium text-navy">{room.floor}</p>
              </div>

              <div>
                <p className="text-muted">Номер</p>
                <p className="font-medium text-navy">{room.number}</p>
              </div>
            </div>

            {room.equipment && (
              <div className="mt-5">
                <p className="text-sm text-muted mb-1">Оснащение</p>
                <p className="text-navy">{room.equipment}</p>
              </div>
            )}

            <div className="mt-6 pt-5 border-t border-line/40 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <p className="text-2xl font-semibold text-fjord">
                  {Number(room.total_cost).toLocaleString('ru-RU')} ₽
                </p>
                <p className="text-xs text-muted mt-1">
                  за весь период проживания
                </p>
              </div>

              <button
                type="button"
                onClick={onBook}
                className="px-7 py-3 rounded-xl bg-navy text-white hover:bg-fjord transition-colors"
              >
                Забронировать
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}