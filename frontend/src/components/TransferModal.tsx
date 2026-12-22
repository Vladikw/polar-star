
import type { Room } from '../api';
import { day, Table } from './staffCommon';

type Booking = {
  id: number;
  number: string;
  guest_name: string;
  hotel_name: string;
  room_number: string;
  check_in: string;
  check_out: string;
};

type Props = {
  booking: Booking;
  rooms: Room[];
  selectedRoomId: number | null;
  loading: boolean;
  saving: boolean;
  onSelect: (id: number) => void;
  onConfirm: () => void;
  onClose: () => void;
};

const btn =
  'rounded-lg bg-navy px-4 py-2.5 text-sm font-medium text-white hover:bg-fjord disabled:cursor-not-allowed disabled:opacity-50';

const btnSecondary =
  'rounded-lg border border-line bg-white px-4 py-2.5 text-sm font-medium text-navy hover:bg-mist disabled:opacity-50';

export default function TransferModal({
  booking,
  rooms,
  selectedRoomId,
  loading,
  saving,
  onSelect,
  onConfirm,
  onClose,
}: Props) {
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget && !saving) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="transfer-modal-title"
        className="flex max-h-[90vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl"
      >
        <div className="flex items-start justify-between border-b border-line px-6 py-5">
          <div>
            <h2
              id="transfer-modal-title"
              className="text-xl font-semibold text-navy"
            >
              Перенос бронирования
            </h2>
            <p className="mt-1 text-sm text-muted">
              № {booking.number}
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            disabled={saving}
            aria-label="Закрыть"
            className="rounded-lg px-3 py-1 text-2xl leading-none text-muted hover:bg-mist hover:text-navy disabled:opacity-50"
          >
            ×
          </button>
        </div>

        <div className="overflow-y-auto px-6 py-5">
          <div className="mb-5 grid gap-3 rounded-xl bg-mist/60 p-4 text-sm sm:grid-cols-2">
            <div>
              <p className="text-muted">Гость</p>
              <p className="mt-1 font-medium text-navy">
                {booking.guest_name}
              </p>
            </div>

            <div>
              <p className="text-muted">Текущий номер</p>
              <p className="mt-1 font-medium text-navy">
                {booking.hotel_name}, № {booking.room_number}
              </p>
            </div>

            <div className="sm:col-span-2">
              <p className="text-muted">Период проживания</p>
              <p className="mt-1 font-medium text-navy">
                {day(booking.check_in)} — {day(booking.check_out)}
              </p>
            </div>
          </div>

          <h3 className="mb-3 text-base font-semibold text-navy">
            Выберите новый номер
          </h3>

          {loading && (
            <div className="rounded-xl border border-line px-4 py-8 text-center text-sm text-muted">
              Ищем свободные номера во всех отелях...
            </div>
          )}

          {!loading && rooms.length === 0 && (
            <div className="rounded-xl border border-line px-4 py-8 text-center text-sm text-muted">
              Свободных номеров на весь период проживания не найдено.
            </div>
          )}

          {!loading && rooms.length > 0 && (
            <div className="overflow-x-auto rounded-xl border border-line">
              <Table
                head={['', 'Отель', 'Номер', 'Тип', 'Вместимость', 'Стоимость']}
                rows={rooms.map((room) => [
                  <input
                    key={room.room_id}
                    type="radio"
                    name="transfer-room"
                    checked={selectedRoomId === room.room_id}
                    onChange={() => onSelect(room.room_id)}
                    aria-label={`Выбрать номер ${room.number}, ${room.hotel_name}`}
                  />,
                  room.hotel_name,
                  room.number,
                  room.room_type,
                  room.capacity,
                  `${room.total_cost} ₽`,
                ])}
              />
            </div>
          )}

          {selectedRoomId !== null && (
            <p className="mt-3 text-sm text-muted">
              Стоимость бронирования будет пересчитана после переноса.
            </p>
          )}
        </div>

        <div className="flex flex-wrap justify-end gap-2 border-t border-line bg-white px-6 py-4">
          <button
            type="button"
            className={btnSecondary}
            disabled={saving}
            onClick={onClose}
          >
            Отмена
          </button>

          <button
            type="button"
            className={btn}
            disabled={!selectedRoomId || loading || saving}
            onClick={onConfirm}
          >
            {saving ? 'Переносим...' : 'Подтвердить перенос'}
          </button>
        </div>
      </div>
    </div>
  );
}
