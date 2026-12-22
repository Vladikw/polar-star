import { useEffect, type ReactNode } from 'react';
import type { Hotel } from '../api';

type Props = {
  hotel: Hotel;
  onClose: () => void;
  /** Картинка отеля: передаётся готовой, чтобы не дублировать логику фото */
  children: ReactNode;
};

export default function HotelModal({ hotel, onClose, children }: Props) {
  // закрытие по Esc
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  return (
    <div
      className="fixed inset-0 z-50 bg-navy/70 flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label={`Информация об отеле ${hotel.name}`}
        className="bg-white rounded-2xl w-full max-w-3xl max-h-[90vh] overflow-y-auto"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between p-5 border-b border-line/40">
          <h2 className="text-xl font-semibold text-navy font-dela">{hotel.name}</h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Закрыть"
            className="text-muted hover:text-navy"
          >
            <span className="material-symbols-outlined">close</span>
          </button>
        </div>

        <div className="aspect-[16/9] bg-mist">{children}</div>

        <div className="p-6">
          {hotel.place && (
            <p className="text-xs uppercase tracking-wider text-fjord mb-3">{hotel.place}</p>
          )}

          {hotel.description && (
            <p className="text-navy leading-relaxed">{hotel.description}</p>
          )}

          <dl className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-6 text-sm">
            {hotel.address && (
              <div>
                <dt className="text-muted">Адрес</dt>
                <dd className="font-medium text-navy">{hotel.address}</dd>
              </div>
            )}
            {hotel.min_price && (
              <div>
                <dt className="text-muted">Стоимость</dt>
                <dd className="font-medium text-navy">
                  от {Number(hotel.min_price).toLocaleString('ru-RU')} ₽ / ночь
                </dd>
              </div>
            )}
            <div>
              <dt className="text-muted">Заезд и выезд</dt>
              <dd className="font-medium text-navy">заезд с 14:00, выезд до 12:00</dd>
            </div>
          </dl>

          <div className="mt-6 pt-5 border-t border-line/40 flex justify-end">
            <a
              href={`/?hotelId=${hotel.id}#booking`}
              onClick={onClose}
              className="px-6 py-3 rounded-xl bg-navy text-white text-center hover:bg-fjord transition-colors"
            >
              Найти номер в этом отеле
            </a>
          </div>
        </div>
      </div>
    </div>
  );
}