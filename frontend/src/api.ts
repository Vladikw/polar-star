const API_URL = 'http://localhost:8000';

export type Hotel = {
  id: number;
  name: string;
  place: string | null;
  description: string | null;
  image_url: string | null;
  min_price: string | null; // Decimal приходит строкой
};

export type Room = {
  room_id: number;
  hotel_id: number;
  hotel_name: string;
  number: string;
  floor: number;
  equipment: string | null;
  room_type: string;
  capacity: number;
  total_cost: string;
};

export async function getHotels(): Promise<Hotel[]> {
  const res = await fetch(`${API_URL}/hotels`);
  if (!res.ok) throw new Error('Не удалось загрузить отели');
  return res.json();
}

export async function findRooms(params: {
  checkIn: string;
  checkOut: string;
  guests: string;
  hotelId: string;
}): Promise<Room[]> {
  const query = new URLSearchParams({
    check_in: params.checkIn,
    check_out: params.checkOut,
    guests_count: params.guests,
  });
  if (params.hotelId) query.set('hotel_id', params.hotelId);

  const res = await fetch(`${API_URL}/bookings/available?${query}`);
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    throw new Error(data?.error?.message ?? 'Не удалось найти номера');
  }
  return res.json();
}