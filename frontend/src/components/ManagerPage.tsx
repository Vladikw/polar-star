import { useState } from 'react';
import { apiGet } from '../api';
import type { Hotel, Me } from '../api';
import { day, Section, Shell, Table, useGet } from './staffCommon';

type HotelRow = {
  hotel_id: number; hotel_name: string; rooms_count: number; nights_total: number;
  nights_occupied: number; occupancy_percent: number; revenue: string;
};
type Report = {
  date_from: string; date_to: string; rooms_count: number; nights_total: number;
  nights_occupied: number; occupancy_percent: number; revenue: string; hotels: HotelRow[];
};
type LoadItem = { hotel_name: string; room_number: string; floor: number; date: string; status: string };

const input = 'rounded-lg border border-line bg-white px-3 py-2 text-navy focus:outline-none focus:border-fjord';
const btn = 'rounded-lg bg-navy px-4 py-2 text-sm text-white hover:bg-fjord disabled:opacity-50';

const iso = (d: Date) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;

function downloadCsv(filename: string, rows: (string | number)[][]) {
  const esc = (v: string | number) => `"${String(v).replace(/"/g, '""')}"`;
  const csv = '\uFEFF' + rows.map((r) => r.map(esc).join(';')).join('\r\n');
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl bg-mist p-4">
      <p className="text-sm text-muted">{label}</p>
      <p className="text-2xl font-semibold text-navy">{value}</p>
    </div>
  );
}

export default function ManagerPage({ me }: { me: Me }) {
  const can = (p: string) => me.rights.includes(p);
  const [from, setFrom] = useState(iso(new Date(Date.now() - 29 * 86400000)));
  const [to, setTo] = useState(iso(new Date()));
  const [hotelId, setHotelId] = useState('');
  const [error, setError] = useState('');

  const datesOk = to >= from;
  const query = `date_from=${from}&date_to=${to}${hotelId ? `&hotel_id=${hotelId}` : ''}`;

  const hotels = useGet<Hotel[]>('/hotels');
  const report = useGet<Report>(`/reports?${query}`, can('reports.read') && datesOk);

  const scopeName = hotelId
    ? (hotels.data ?? []).find((h) => String(h.id) === hotelId)?.name ?? 'отель'
    : 'вся сеть';

  const exportReport = () => {
    const r = report.data;
    if (!r) return;
    downloadCsv(`otchet_${from}_${to}.csv`, [
      ['Период', `${day(from)} — ${day(to)}`, 'Охват', scopeName],
      [],
      ['Отель', 'Номеров', 'Ночей всего', 'Ночей занято', 'Загрузка, %', 'Выручка, ₽'],
      ...r.hotels.map((h) => [h.hotel_name, h.rooms_count, h.nights_total, h.nights_occupied,
        h.occupancy_percent, h.revenue]),
      ['Итого', r.rooms_count, r.nights_total, r.nights_occupied, r.occupancy_percent, r.revenue],
    ]);
  };

  const exportLoadPlan = async () => {
    setError('');
    try {
      const items = await apiGet<LoadItem[]>(`/reports/load-plan?${query}`);
      downloadCsv(`plan_zagruzki_${from}_${to}.csv`, [
        ['Отель', 'Номер', 'Этаж', 'Дата', 'Статус'],
        ...items.map((i) => [i.hotel_name, i.room_number, i.floor, i.date, i.status]),
      ]);
    } catch (e) { setError((e as Error).message); }
  };

  return (
    <Shell me={me} title="Руководитель сети">
      {error && <div className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}

      {can('reports.read') && (
        <Section title="Отчёты по загрузке и выручке" state={datesOk ? report : undefined}>
          <div className="mb-4 flex flex-wrap items-center gap-3">
            <select className={input} value={hotelId} onChange={(e) => setHotelId(e.target.value)}>
              <option value="">Вся сеть</option>
              {(hotels.data ?? []).map((h) => <option key={h.id} value={h.id}>{h.name}</option>)}
            </select>
            <input className={input} type="date" value={from} onChange={(e) => setFrom(e.target.value)} />
            <input className={input} type="date" value={to} onChange={(e) => setTo(e.target.value)} />
            <button className={btn} disabled={!report.data || !datesOk} onClick={exportReport}>
              Скачать отчёт (CSV)
            </button>
            <button className={btn} disabled={!datesOk} onClick={exportLoadPlan}>
              Скачать план загрузки (CSV)
            </button>
          </div>

          {!datesOk && <p className="text-red-600">Дата окончания раньше даты начала.</p>}

          {datesOk && report.data && (
            <>
              <div className="mb-6 grid gap-4 sm:grid-cols-3">
                <Stat label="Выручка" value={`${report.data.revenue} ₽`} />
                <Stat label="Загрузка" value={`${report.data.occupancy_percent}%`} />
                <Stat label="Занято ночей"
                      value={`${report.data.nights_occupied} из ${report.data.nights_total}`} />
              </div>
              <Table
                head={['Отель', 'Номеров', 'Ночей занято', 'Загрузка, %', 'Выручка, ₽']}
                rows={report.data.hotels.map((h) => [
                  h.hotel_name, h.rooms_count, `${h.nights_occupied} / ${h.nights_total}`,
                  h.occupancy_percent, h.revenue,
                ])}
              />
            </>
          )}
        </Section>
      )}
    </Shell>
  );
}