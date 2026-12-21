import { useState } from 'react';
import type { FloorPlanRoom } from '../api';

type Props = {
  rooms: FloorPlanRoom[];
  guests: number;
  availableRoomIds: number[];
  onSelectRoom: (roomId: number) => void;
  selectedRoomId?: number | null;
  /** С какой стороны плана восходит солнце (по умолчанию — справа) */
  sunrise?: Side;
};

type Side = 'top' | 'right' | 'bottom';

type State = 'free' | 'busy' | 'unavailable';

// Палитра: нейтральный серый + один акцент
const C = {
  wall: '#6B7280',
  floor: '#FFFFFF',
  corridor: '#F3F4F6',
  line: '#9CA3AF',
  text: '#1F2937',
  muted: '#9CA3AF',
  accent: '#E21A1A',
  accentSoft: '#FDECEC',
  disabled: '#E5E7EB',
  sun: '#F59E0B',
};

const ROOM_W = 305;
const ROOM_H = 125;
const CORRIDOR_Y = 135;
const CORRIDOR_H = 70;

const positions = [
  { x: 70, y: 10, top: true },
  { x: 375, y: 10, top: true },
  { x: 70, y: 205, top: false },
  { x: 375, y: 205, top: false },
];

// стороны плана, на которые у номера есть окна
const roomSides = (pos: (typeof positions)[number]): Side[] => {
  const sides: Side[] = [pos.top ? 'top' : 'bottom'];
  if (pos.x === 375) sides.push('right');
  return sides;
};

const SUN_POS: Record<Side, { x: number; y: number; labelBelow: boolean }> = {
  top: { x: 350, y: -16, labelBelow: false },
  bottom: { x: 350, y: 356, labelBelow: false },
  right: { x: 714, y: 165, labelBelow: true },
};

export default function HotelFloorPlan({
  rooms,
  guests,
  availableRoomIds,
  onSelectRoom,
  selectedRoomId = null,
  sunrise = 'right',
}: Props) {
  const [hovered, setHovered] = useState<number | null>(null);

  const sortedRooms = [...rooms].sort(
    (a, b) => Number(a.number) - Number(b.number),
  );

  const getState = (room: FloorPlanRoom): State => {
    if (!room.is_free) return 'busy';
    if (room.capacity < guests || !availableRoomIds.includes(room.room_id)) {
      return 'unavailable';
    }
    return 'free';
  };

  const statusText: Record<State, string> = {
    free: 'свободен',
    busy: 'занят',
    unavailable: 'недоступен',
  };

  return (
    <section className="mb-10">
      <h2 className="text-2xl font-semibold text-navy mb-2">Выбор номера</h2>
      <p className="text-sm text-muted mb-5">
        Выберите свободный номер на схеме.
      </p>

      <div className="bg-white border border-line rounded-xl p-3 md:p-6">
        <svg
          viewBox="-50 -45 840 430"
          role="group"
          aria-label="Схема расположения номеров"
          className="w-full h-auto max-w-3xl mx-auto"
        >
          {/* Коридор */}
          <rect
            x="20"
            y={CORRIDOR_Y}
            width="660"
            height={CORRIDOR_H}
            fill={C.corridor}
          />
          <text
            x="400"
            y={CORRIDOR_Y + CORRIDOR_H / 2 + 5}
            textAnchor="middle"
            fill={C.muted}
            fontSize="13"
          >
            Коридор
          </text>

          {/* Лестница */}
          <g stroke={C.line} strokeWidth="1.5">
            {[0, 1, 2, 3, 4, 5].map((i) => (
              <line
                key={i}
                x1={26 + i * 7}
                y1={CORRIDOR_Y + 8}
                x2={26 + i * 7}
                y2={CORRIDOR_Y + CORRIDOR_H - 8}
              />
            ))}
          </g>

          {sortedRooms.map((room, index) => {
            const pos = positions[index];
            if (!pos) return null;

            const state = getState(room);
            const sunny = roomSides(pos).includes(sunrise);
            const canBook = state === 'free';
            const selected = selectedRoomId === room.room_id;
            const hover = canBook && hovered === room.room_id && !selected;

            const fill = selected
              ? C.accent
              : state === 'busy'
                ? C.disabled
                : state === 'unavailable'
                  ? C.corridor
                  : hover
                    ? C.accentSoft
                    : C.floor;

            const textColor = selected
              ? '#FFFFFF'
              : canBook
                ? C.text
                : C.muted;

            const furniture = selected ? '#FFFFFF' : canBook ? C.line : '#C9CDD3';

            // дверь в стене, обращённой к коридору
            const wallY = pos.top ? pos.y + ROOM_H : pos.y;
            const hx = pos.x + 60;
            const leaf = pos.top
              ? `M ${hx} ${wallY} V ${wallY - 38} A 38 38 0 0 1 ${hx + 38} ${wallY}`
              : `M ${hx} ${wallY} V ${wallY + 38} A 38 38 0 0 0 ${hx + 38} ${wallY}`;

            // кровати: одна на 1–2 гостей, две на 3–4
            const bedCount = Math.min(Math.ceil(room.capacity / 2), 2);
            const bedW = 62;
            const bedH = 70;
            const bedsLeft =
              pos.x + ROOM_W - 24 - bedCount * bedW - (bedCount - 1) * 10;
            const bedY = pos.top ? pos.y + 22 : pos.y + ROOM_H - 22 - bedH;

            return (
              <g
                key={room.room_id}
                role={canBook ? 'button' : undefined}
                tabIndex={canBook ? 0 : undefined}
                aria-label={`Номер ${room.number}, ${statusText[state]}`}
                aria-pressed={canBook ? selected : undefined}
                onClick={() => canBook && onSelectRoom(room.room_id)}
                onMouseEnter={() => setHovered(room.room_id)}
                onMouseLeave={() => setHovered(null)}
                onKeyDown={(e) => {
                  if (canBook && (e.key === 'Enter' || e.key === ' ')) {
                    e.preventDefault();
                    onSelectRoom(room.room_id);
                  }
                }}
                style={{ cursor: canBook ? 'pointer' : 'default', outline: 'none' }}
              >
                <title>
                  {`Номер ${room.number} — ${room.room_type}, до ${room.capacity} гостей, ${statusText[state]}${sunny ? ', окна на восход' : ''}`}
                </title>

                <rect
                  x={pos.x}
                  y={pos.y}
                  width={ROOM_W}
                  height={ROOM_H}
                  fill={fill}
                  stroke={C.wall}
                  strokeWidth="1.5"
                />

                {/* проём */}
                <rect
                  x={hx}
                  y={wallY - 1.5}
                  width="38"
                  height="3"
                  fill={C.corridor}
                />
                <path
                  d={leaf}
                  fill="none"
                  stroke={furniture}
                  strokeWidth="1"
                />

                {/* кровати */}
                {Array.from({ length: bedCount }).map((_, i) => {
                  const bx = bedsLeft + i * (bedW + 10);
                  return (
                    <g key={i} stroke={furniture} strokeWidth="1.2" fill="none">
                      <rect x={bx} y={bedY} width={bedW} height={bedH} rx="4" />
                      <rect
                        x={bx + 8}
                        y={pos.top ? bedY + 7 : bedY + bedH - 21}
                        width={bedW - 16}
                        height="14"
                        rx="3"
                      />
                    </g>
                  );
                })}

                {/* подписи */}
                <text
                  x={pos.x + 24}
                  y={pos.y + (pos.top ? 48 : 62)}
                  fill={textColor}
                  fontSize="26"
                  fontWeight="600"
                >
                  {room.number}
                </text>
                <text
                  x={pos.x + 24}
                  y={pos.y + (pos.top ? 70 : 84)}
                  fill={textColor}
                  fontSize="13"
                >
                  {room.room_type}
                </text>
                <text
                  x={pos.x + 24}
                  y={pos.y + (pos.top ? 88 : 102)}
                  fill={selected ? '#FFFFFF' : C.muted}
                  fontSize="12"
                >
                  до {room.capacity} гостей
                </text>
              </g>
            );
          })}

          {/* наружная стенка поверх комнат */}
          <rect
            x="20"
            y="10"
            width="660"
            height="320"
            fill="none"
            stroke={C.wall}
            strokeWidth="3"
            pointerEvents="none"
          />

          {/* Окна во внешних стенах */}
          {positions.flatMap((pos) =>
            roomSides(pos).map((side) => {
              const color = side === sunrise ? C.sun : C.line;
              const key = `${pos.x}-${pos.y}-${side}`;

              if (side === 'right') {
                const x = 680;
                const y = pos.y + ROOM_H / 2 - 35;
                return (
                  <g key={key} pointerEvents="none">
                    <rect x={x - 3.5} y={y} width="7" height="70" fill="#fff" />
                    <path
                      d={`M ${x - 3.5} ${y} H ${x + 3.5} M ${x - 3.5} ${y + 70} H ${x + 3.5} M ${x - 1.2} ${y} V ${y + 70} M ${x + 1.2} ${y} V ${y + 70}`}
                      stroke={color}
                      strokeWidth="1.2"
                      fill="none"
                    />
                  </g>
                );
              }

              const x = pos.x + ROOM_W / 2 - 45;
              const y = side === 'top' ? pos.y : pos.y + ROOM_H;
              return (
                <g key={key} pointerEvents="none">
                  <rect x={x} y={y - 3.5} width="90" height="7" fill="#fff" />
                  <path
                    d={`M ${x} ${y - 3.5} V ${y + 3.5} M ${x + 90} ${y - 3.5} V ${y + 3.5} M ${x} ${y - 1.2} H ${x + 90} M ${x} ${y + 1.2} H ${x + 90}`}
                    stroke={color}
                    strokeWidth="1.2"
                    fill="none"
                  />
                </g>
              );
            }),
          )}

          {/* Восход */}
          {(() => {
            const { x, y, labelBelow } = SUN_POS[sunrise];
            return (
              <g pointerEvents="none">
                <circle cx={x} cy={y} r="7" fill={C.sun} />
                <g stroke={C.sun} strokeWidth="1.8" strokeLinecap="round">
                  {Array.from({ length: 8 }).map((_, i) => {
                    const a = (i * Math.PI) / 4;
                    return (
                      <line
                        key={i}
                        x1={x + Math.cos(a) * 11}
                        y1={y + Math.sin(a) * 11}
                        x2={x + Math.cos(a) * 15}
                        y2={y + Math.sin(a) * 15}
                      />
                    );
                  })}
                </g>
                <text
                  x={labelBelow ? x : x + 24}
                  y={labelBelow ? y + 34 : y + 5}
                  textAnchor={labelBelow ? 'middle' : 'start'}
                  fill={C.muted}
                  fontSize="13"
                >
                  Восход
                </text>
              </g>
            );
          })()}
        </svg>

        {/* Обозначения */}
        <div className="flex flex-wrap gap-x-6 gap-y-2 mt-4 text-sm text-muted justify-center">
          <span className="flex items-center gap-2">
            <span className="w-4 h-4 rounded-sm border border-gray-500 bg-white" />
            Свободен
          </span>
          <span className="flex items-center gap-2">
            <span
              className="w-4 h-4 rounded-sm border"
              style={{ background: C.accent, borderColor: C.accent }}
            />
            Выбран
          </span>
          <span className="flex items-center gap-2">
            <span className="w-4 h-4 rounded-sm border border-gray-300 bg-gray-200" />
            Занят
          </span>
          <span className="flex items-center gap-2">
            <span className="w-4 h-4 rounded-sm border border-gray-300 bg-gray-100" />
            Не подходит по вместимости
          </span>
          <span className="flex items-center gap-2">
            <svg width="22" height="8" aria-hidden="true">
              <path
                d="M0 1 H22 M0 7 H22"
                stroke={C.line}
                strokeWidth="1.2"
              />
            </svg>
            Окно
          </span>
          <span className="flex items-center gap-2">
            <svg width="22" height="8" aria-hidden="true">
              <path
                d="M0 1 H22 M0 7 H22"
                stroke={C.sun}
                strokeWidth="1.2"
              />
            </svg>
            Окно на восход
          </span>
        </div>
      </div>
    </section>
  );
}
