
import { useEffect, useState, type FormEvent } from 'react';
import { ApiError, apiPost, apiPut, findRooms, getFloorPlan } from '../api';
import type { FloorPlanRoom, Hotel, Me, Room } from '../api';
import { day, Section, Shell, Table, useGet } from './staffCommon';
import HotelFloorPlan from './HotelFloorPlan';
import RoomModal from './RoomModal';
import TransferModal from './TransferModal';

type BookingItem = {
  id: number;
  number: string;
  guest_name: string;
  hotel_name: string;
  room_number: string;
  check_in: string;
  check_out: string;
  guests_count: number;
  total_cost: string;
  status: string;
};

type Guest = {
  id: number;
  last_name: string;
  first_name: string;
  middle_name: string | null;
  phone: string;
  email: string | null;
};

const input = 'rounded-lg border border-line bg-white px-3 py-2 text-navy focus:outline-none focus:border-fjord';
const btn = 'rounded-lg bg-navy px-4 py-2 text-sm text-white hover:bg-fjord disabled:opacity-50';
const btnSmall = 'rounded-lg border border-line px-3 py-1 text-xs text-navy hover:bg-mist';

const emptyGuest = {
  last_name: '',
  first_name: '',
  middle_name: '',
  phone: '',
  email: '',
  consent_pd: false,
};

function GuestFields({
  value,
  onChange,
}: {
  value: typeof emptyGuest;
  onChange: (v: typeof emptyGuest) => void;
}) {
  const set = (k: keyof typeof emptyGuest, v: string | boolean) =>
    onChange({ ...value, [k]: v });

  return (
    <div className="grid gap-3 sm:grid-cols-2">
      <input
        className={input}
        placeholder="Фамилия *"
        value={value.last_name}
        required
        onChange={(e) => set('last_name', e.target.value)}
      />
      <input
        className={input}
        placeholder="Имя *"
        value={value.first_name}
        required
        onChange={(e) => set('first_name', e.target.value)}
      />
      <input
        className={input}
        placeholder="Отчество"
        value={value.middle_name}
        onChange={(e) => set('middle_name', e.target.value)}
      />
      <input
        className={input}
        placeholder="Телефон *"
        value={value.phone}
        required
        onChange={(e) => set('phone', e.target.value)}
      />
      <input
        className={input}
        placeholder="Email"
        value={value.email}
        onChange={(e) => set('email', e.target.value)}
      />
      <label className="flex items-center gap-2 text-sm text-navy">
        <input
          type="checkbox"
          checked={value.consent_pd}
          onChange={(e) => set('consent_pd', e.target.checked)}
        />
        Согласие на обработку персональных данных *
      </label>
    </div>
  );
}

const guestPayload = (g: typeof emptyGuest) => ({
  ...g,
  middle_name: g.middle_name.trim() || null,
  email: g.email.trim() || null,
});

export default function AdminPage({ me }: { me: Me }) {
  const can = (p: string) => me.rights.includes(p);

  const [tick, setTick] = useState(0);
  const refresh = () => setTick((t) => t + 1);

  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const fail = (e: unknown) => {
    setMessage('');
    setError((e as ApiError).message);
  };

  const ok = (m: string) => {
    setError('');
    setMessage(m);
  };

  // Список бронирований
  const bookings = useGet<BookingItem[]>(
    `/bookings?limit=30&r=${tick}`,
    can('bookings.read'),
  );

  const act = async (
    id: number,
    action: 'confirm' | 'check-in' | 'check-out' | 'cancel',
    label: string,
  ) => {
    if (action === 'cancel' && !window.confirm('Отменить бронирование?')) return;

    try {
      await apiPost(`/bookings/${id}/${action}`);
      ok(`${label}: выполнено`);
      refresh();
    } catch (e) {
      fail(e);
    }
  };

  // Перенос бронирования A4
  const [transferBooking, setTransferBooking] = useState<BookingItem | null>(null);
  const [transferRooms, setTransferRooms] = useState<Room[]>([]);
  const [transferRoomId, setTransferRoomId] = useState<number | null>(null);
  const [transferLoading, setTransferLoading] = useState(false);
  const [transferSaving, setTransferSaving] = useState(false);

  const closeTransfer = () => {
    if (transferSaving) return;

    setTransferBooking(null);
    setTransferRooms([]);
    setTransferRoomId(null);
  };

  const openTransfer = async (booking: BookingItem) => {
    setError('');
    setMessage('');
    setTransferBooking(booking);
    setTransferRooms([]);
    setTransferRoomId(null);
    setTransferLoading(true);

    try {
      const available = await findRooms({
        checkIn: booking.check_in.slice(0, 10),
        checkOut: booking.check_out.slice(0, 10),
        guests: String(booking.guests_count),
        hotelId: '',
      });

      // Не показываем текущий номер как вариант переноса.
      setTransferRooms(
        available.filter((room) => room.room_id !== undefined),
      );
    } catch (e) {
      setTransferBooking(null);
      fail(e);
    } finally {
      setTransferLoading(false);
    }
  };

  const submitTransfer = async () => {
    if (!transferBooking || transferRoomId === null) {
      setError('Выберите новый номер');
      return;
    }

    const selectedRoom = transferRooms.find(
      (room) => room.room_id === transferRoomId,
    );

    if (!selectedRoom) return;

    const confirmed = window.confirm(
      `Перенести бронирование № ${transferBooking.number} в отель "${selectedRoom.hotel_name}", номер ${selectedRoom.number}? Стоимость будет пересчитана.`,
    );

    if (!confirmed) return;

    try {
      setTransferSaving(true);

      await apiPut(`/bookings/${transferBooking.id}`, {
        room_id: transferRoomId,
      });

      setTransferBooking(null);
      setTransferRooms([]);
      setTransferRoomId(null);

      ok('Перенос выполнен. Стоимость бронирования пересчитана.');
      refresh();
    } catch (e) {
      fail(e);
    } finally {
      setTransferSaving(false);
    }
  };

  const actions = (b: BookingItem) => (
    <div className="flex flex-wrap gap-2">
      {b.status === 'Создано' && can('bookings.update') && (
        <button
          type="button"
          className={btnSmall}
          onClick={() => act(b.id, 'confirm', 'Подтверждение')}
        >
          Подтвердить
        </button>
      )}

      {b.status === 'Подтверждено' && can('bookings.checkin') && (
        <button
          type="button"
          className={btnSmall}
          onClick={() => act(b.id, 'check-in', 'Заселение')}
        >
          Заселить
        </button>
      )}

      {b.status === 'Исполняется' && can('bookings.checkout') && (
        <button
          type="button"
          className={btnSmall}
          onClick={() => act(b.id, 'check-out', 'Выселение')}
        >
          Выселить
        </button>
      )}

      {(b.status === 'Создано' || b.status === 'Подтверждено') &&
        can('bookings.update') && (
          <button
            type="button"
            className={btnSmall}
            onClick={() => openTransfer(b)}
          >
            Перенести
          </button>
        )}

      {(b.status === 'Создано' || b.status === 'Подтверждено') &&
        can('bookings.update') && (
          <button
            type="button"
            className={btnSmall}
            onClick={() => act(b.id, 'cancel', 'Отмена')}
          >
            Отменить
          </button>
        )}
    </div>
  );

  // Поиск свободных номеров и создание бронирования
  const hotels = useGet<Hotel[]>('/hotels');

  const [checkIn, setCheckIn] = useState('');
  const [checkOut, setCheckOut] = useState('');
  const [guestsCount, setGuestsCount] = useState('1');
  const [hotelId, setHotelId] = useState('');
  const [rooms, setRooms] = useState<Room[] | null>(null);
  const [selected, setSelected] = useState<number[]>([]);
  const [searching, setSearching] = useState(false);

  const search = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setSearching(true);
    setSelected([]);

    try {
      setRooms(await findRooms({ checkIn, checkOut, guests: guestsCount, hotelId }));
    } catch (err) {
      fail(err);
      setRooms(null);
    } finally {
      setSearching(false);
    }
  };

  const toggle = (id: number) =>
    setSelected((s) =>
      s.includes(id) ? s.filter((x) => x !== id) : [...s, id],
    );

  const total = (rooms ?? [])
    .filter((r) => selected.includes(r.room_id))
    .reduce((sum, r) => sum + Number(r.total_cost), 0);

  const [guestMode, setGuestMode] = useState<'existing' | 'new'>('existing');
  const [gq, setGq] = useState('');
  const [chosen, setChosen] = useState<Guest | null>(null);
  const [newGuest, setNewGuest] = useState(emptyGuest);

  const found = useGet<Guest[]>(
    `/guests/search?q=${encodeURIComponent(gq)}`,
    can('guests.read') && guestMode === 'existing' && gq.trim().length > 0,
  );

  const createBooking = async (e: FormEvent) => {
    e.preventDefault();

    if (selected.length === 0)
      return setError('Выберите хотя бы один номер');

    if (guestMode === 'existing' && !chosen)
      return setError('Выберите гостя из списка');

    if (guestMode === 'new' && !newGuest.consent_pd)
      return setError('Нужно согласие на обработку данных');

    try {
      const body = {
        room_ids: selected,
        check_in: checkIn,
        check_out: checkOut,
        guests_count: Number(guestsCount),
        ...(guestMode === 'existing'
          ? { guest_id: chosen!.id }
          : { guest: guestPayload(newGuest) }),
      };

      const created = await apiPost<{ number: string }>('/bookings', body);

      ok(`Бронирование создано: ${created.number}`);
      setRooms(null);
      setSelected([]);
      setChosen(null);
      setNewGuest(emptyGuest);
      setGq('');
      refresh();
    } catch (err) {
      fail(err);
    }
  };

  // Планировка и окно номера
  const [floor, setFloor] = useState(1);
  const [floorPlan, setFloorPlan] = useState<FloorPlanRoom[]>([]);
  const [floorError, setFloorError] = useState('');
  const [floorLoading, setFloorLoading] = useState(false);
  const [viewRoom, setViewRoom] = useState<Room | null>(null);

  useEffect(() => {
    if (!rooms || !hotelId || !(checkOut > checkIn)) {
      setFloorPlan([]);
      return;
    }

    setFloorLoading(true);
    setFloorError('');

    getFloorPlan({ hotelId, floor, checkIn, checkOut })
      .then(setFloorPlan)
      .catch((e) => {
        setFloorPlan([]);
        setFloorError((e as Error).message);
      })
      .finally(() => setFloorLoading(false));
  }, [rooms, hotelId, floor, checkIn, checkOut]);

  // Карточка гостя
  const [card, setCard] = useState(emptyGuest);

  const createGuest = async (e: FormEvent) => {
    e.preventDefault();

    if (!card.consent_pd)
      return setError('Нужно согласие на обработку данных');

    try {
      await apiPost('/guests', guestPayload(card));
      ok('Карточка гостя создана');
      setCard(emptyGuest);
    } catch (err) {
      fail(err);
    }
  };

  return (
    <Shell me={me} title="Рабочее место администратора">
      {(message || error) && (
        <div className={`rounded-xl px-4 py-3 text-sm ${error ? 'bg-red-50 text-red-700' : 'bg-green-50 text-green-700'}`}>
          {error || message}
        </div>
      )}

      {can('bookings.create') && (
        <Section title="Свободные номера и новое бронирование">
          <form onSubmit={search} className="mb-4 grid gap-3 sm:grid-cols-5">
            <input
              className={input}
              type="date"
              value={checkIn}
              required
              onChange={(e) => setCheckIn(e.target.value)}
            />
            <input
              className={input}
              type="date"
              value={checkOut}
              required
              onChange={(e) => setCheckOut(e.target.value)}
            />
            <input
              className={input}
              type="number"
              min={1}
              value={guestsCount}
              required
              onChange={(e) => setGuestsCount(e.target.value)}
            />
            <select
              className={input}
              value={hotelId}
              onChange={(e) => setHotelId(e.target.value)}
            >
              <option value="">Все отели</option>
              {(hotels.data ?? []).map((h) => (
                <option key={h.id} value={h.id}>{h.name}</option>
              ))}
            </select>
            <button className={btn} disabled={searching}>
              {searching ? 'Поиск…' : 'Найти'}
            </button>
          </form>

          {rooms && (
            <form onSubmit={createBooking} className="grid gap-4">
              <Table
                head={['', 'Отель', 'Номер', 'Тип', 'Мест', 'Оснащение', 'Стоимость', '']}
                rows={rooms.map((r) => [
                  <input
                    key={r.room_id}
                    type="checkbox"
                    checked={selected.includes(r.room_id)}
                    onChange={() => toggle(r.room_id)}
                  />,
                  r.hotel_name,
                  r.number,
                  r.room_type,
                  r.capacity,
                  r.equipment ?? '—',
                  `${r.total_cost} ₽`,
                  <button
                    key={`v${r.room_id}`}
                    type="button"
                    className={btnSmall}
                    onClick={() => setViewRoom(r)}
                  >
                    Фото и детали
                  </button>,
                ])}
              />

              {rooms.length > 0 && (
                <>
                  <p className="text-sm text-muted">
                    Выбрано номеров: {selected.length}, итого {total.toFixed(2)} ₽
                  </p>

                  <div className="flex gap-4 text-sm text-navy">
                    <label>
                      <input
                        type="radio"
                        checked={guestMode === 'existing'}
                        onChange={() => setGuestMode('existing')}
                      />
                      Гость из справочника
                    </label>

                    {can('guests.create') && (
                      <label>
                        <input
                          type="radio"
                          checked={guestMode === 'new'}
                          onChange={() => setGuestMode('new')}
                        />
                        Новый гость
                      </label>
                    )}
                  </div>

                  {guestMode === 'existing' ? (
                    <div className="grid gap-2">
                      <input
                        className={`${input} max-w-sm`}
                        placeholder="Фамилия или телефон"
                        value={gq}
                        onChange={(e) => {
                          setGq(e.target.value);
                          setChosen(null);
                        }}
                      />

                      {chosen && (
                        <p className="text-sm">
                          Выбран: {chosen.last_name} {chosen.first_name}, {chosen.phone}
                        </p>
                      )}

                      {!chosen && gq.trim() && (found.data ?? []).map((g) => (
                        <button
                          type="button"
                          key={g.id}
                          className={`${btnSmall} w-fit`}
                          onClick={() => setChosen(g)}
                        >
                          {g.last_name} {g.first_name} · {g.phone}
                        </button>
                      ))}
                    </div>
                  ) : (
                    <GuestFields value={newGuest} onChange={setNewGuest} />
                  )}

                  <button className={`${btn} w-fit`}>
                    Создать бронирование
                  </button>
                </>
              )}
            </form>
          )}

          {rooms && hotelId && (
            <div className="mt-8">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
                <h3 className="text-lg font-semibold text-navy">
                  Планировка отеля
                </h3>

                <div className="flex gap-2">
                  {[1, 2, 3].map((f) => (
                    <button
                      key={f}
                      type="button"
                      onClick={() => setFloor(f)}
                      aria-pressed={floor === f}
                      className={`rounded-lg border px-4 py-2 text-sm transition ${
                        floor === f
                          ? 'border-navy bg-navy text-white'
                          : 'border-line bg-white text-navy hover:border-fjord'
                      }`}
                    >
                      {f} этаж
                    </button>
                  ))}
                </div>
              </div>

              {floorLoading && (
                <p className="text-muted">Загружаем планировку…</p>
              )}
              {floorError && <p className="text-red-600">{floorError}</p>}

              {!floorLoading && !floorError && (
                <HotelFloorPlan
                  rooms={floorPlan}
                  guests={Number(guestsCount)}
                  availableRoomIds={rooms.map((r) => r.room_id)}
                  selectedRoomId={viewRoom?.room_id ?? null}
                  onSelectRoom={(id) => {
                    const r = rooms.find((x) => x.room_id === id);
                    if (r) setViewRoom(r);
                  }}
                />
              )}
            </div>
          )}
        </Section>
      )}

      {can('bookings.read') && (
        <Section title="Бронирования" state={bookings}>
          <Table
            head={['№', 'Гость', 'Отель', 'Номер', 'Даты', 'Сумма', 'Статус', 'Действия']}
            rows={(bookings.data ?? []).map((b) => [
              b.number,
              b.guest_name,
              b.hotel_name,
              b.room_number,
              `${day(b.check_in)} — ${day(b.check_out)}`,
              `${b.total_cost} ₽`,
              b.status,
              actions(b),
            ])}
          />
        </Section>
      )}

      {can('guests.create') && (
        <Section title="Новая карточка гостя">
          <form onSubmit={createGuest} className="grid gap-4">
            <GuestFields value={card} onChange={setCard} />
            <button className={`${btn} w-fit`}>Создать карточку</button>
          </form>
        </Section>
      )}

      {transferBooking && (
        <TransferModal
          booking={transferBooking}
          rooms={transferRooms}
          selectedRoomId={transferRoomId}
          loading={transferLoading}
          saving={transferSaving}
          onSelect={setTransferRoomId}
          onConfirm={submitTransfer}
          onClose={closeTransfer}
        />
      )}

      {viewRoom && (
        <RoomModal
          room={viewRoom}
          onClose={() => setViewRoom(null)}
          onBook={() => {
            if (!selected.includes(viewRoom.room_id)) toggle(viewRoom.room_id);
            setViewRoom(null);
          }}
        />
      )}
    </Shell>
  );
}
