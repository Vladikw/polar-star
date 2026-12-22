import { useEffect, useState } from 'react';
import { getHotels, type Hotel } from '../api';
import HotelModal from './HotelModal';

const HOTEL_IMAGES = [
  '/images/hotels/hotel-1.jpg',
  '/images/hotels/hotel-2.jpg',
  '/images/hotels/hotel-3.jpg',
];

function fallbackImage(hotel: Hotel): string {
  const text = `${hotel.name} ${hotel.place ?? ''}`.toLowerCase();
  if (text.includes('хибин')) return '/images/hotels/hotel-3.jpg';
  if (text.includes('север')) return '/images/hotels/hotel-2.jpg';
  if (text.includes('центр')) return '/images/hotels/hotel-1.jpg';
  return HOTEL_IMAGES[(Math.max(hotel.id, 1) - 1) % HOTEL_IMAGES.length];
}

function HotelImage({ hotel }: { hotel: Hotel }) {
  const fallback = fallbackImage(hotel);
  const [src, setSrc] = useState(hotel.image_url || fallback);

  useEffect(() => {
    setSrc(hotel.image_url || fallback);
  }, [hotel.image_url, fallback]);

  return (
    <img
      src={src}
      alt={hotel.name}
      loading="lazy"
      className="w-full h-full object-cover"
      onError={() => {
        if (src !== fallback) setSrc(fallback);
      }}
    />
  );
}

export default function HotelsSection() {
  const [hotels, setHotels] = useState<Hotel[]>([]);
  const [error, setError] = useState('');
  const [selected, setSelected] = useState<Hotel | null>(null);

  useEffect(() => {
    getHotels().then(setHotels).catch((e) => setError(e.message));
  }, []);

  return (
    <section className="max-w-7xl mx-auto px-6 md:px-12 pt-20 pb-24" id="hotels">
      <div className="mb-12">
        <span className="text-xs uppercase tracking-wider text-fjord">Коллекция локаций</span>
        <h2 className="text-3xl md:text-4xl font-semibold text-navy mt-1 font-dela">Наши отели</h2>
      </div>

      {error && <p className="text-red-600 mb-6">{error}</p>}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
        {hotels.map((hotel) => (
          <article key={hotel.id} className="bg-white rounded-2xl overflow-hidden card-shadow flex flex-col">
            <div className="relative aspect-[4/3] bg-mist">
              <HotelImage hotel={hotel} />
              {hotel.place && (
                <span className="absolute top-3 right-3 bg-navy/85 text-white text-xs px-3 py-1 rounded-full">
                  {hotel.place}
                </span>
              )}
            </div>
            <div className="p-6 flex flex-col flex-grow">
              <h3 className="text-lg font-semibold text-navy mb-2 font-dela">{hotel.name}</h3>
              <p className="text-sm text-muted flex-grow">{hotel.description}</p>
              <div className="mt-4 pt-4 border-t border-line/40 flex items-center justify-between">
                {hotel.min_price && (
                  <span className="text-sm font-medium text-fjord">
                    от {Number(hotel.min_price).toLocaleString('ru-RU')} ₽ / ночь
                  </span>
                )}
                <button
                  type="button"
                  onClick={() => setSelected(hotel)}
                  className="text-sm font-semibold text-navy flex items-center gap-1 hover:text-fjord"
                >
                  Подробнее
                  <span className="material-symbols-outlined text-base">arrow_forward</span>
                </button>
              </div>
            </div>
          </article>
        ))}
      </div>

      {selected && (
        <HotelModal hotel={selected} onClose={() => setSelected(null)}>
          <HotelImage hotel={selected} />
        </HotelModal>
      )}
    </section>
  );
}