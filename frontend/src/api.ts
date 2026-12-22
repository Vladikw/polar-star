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
  image_urls: string[];
};

export type FloorPlanRoom = {
  room_id: number;
  number: string;
  floor: number;
  plan_position: string | null;
  room_type: string;
  capacity: number;
  is_free: boolean;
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


export type BookingCreateData = {
  room_ids: number[];
  check_in: string;
  check_out: string;
  guests_count: number;
  guest: {
    last_name: string;
    first_name: string;
    middle_name: string | null;
    phone: string;
    email: string | null;
    consent_pd: boolean;
  };
};

export type Booking = {
  id: number;
  number: string;
  guest_id: number;
  room_ids: number[];
  check_in: string;
  check_out: string;
  guests_count: number;
  total_cost: string;
  status: string;
  created_at: string;
};

export async function createBooking(
  data: BookingCreateData,
): Promise<Booking> {
  const res = await fetch(`${API_URL}/bookings`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  });

  if (!res.ok) {
    const error = await res.json().catch(() => null);

    const message =
      error?.error?.message ??
      (typeof error?.detail === 'string' ? error.detail : null) ??
      'Не удалось создать бронирование. Попробуйте ещё раз.';

    throw new Error(message);
  }

  return res.json();
}

export type PaymentResult = {
  success: boolean;
  expired: boolean;
};

export async function payBooking(
  bookingId: number,
): Promise<PaymentResult> {
  const res = await fetch(`${API_URL}/bookings/${bookingId}/pay`, {
    method: 'POST',
  });

  if (!res.ok) {
    const error = await res.json().catch(() => null);

    const message =
      error?.error?.message ??
      (typeof error?.detail === 'string' ? error.detail : null) ??
      'Не удалось выполнить оплату. Попробуйте ещё раз.';

    throw new Error(message);
  }

  return res.json();
}

export async function getFloorPlan(params: {
  hotelId: string;
  floor: number;
  checkIn: string;
  checkOut: string;
}): Promise<FloorPlanRoom[]> {
  const query = new URLSearchParams({
    hotel_id: params.hotelId,
    floor: String(params.floor),
    check_in: params.checkIn,
    check_out: params.checkOut,
  });

  const res = await fetch(`${API_URL}/rooms/plan?${query}`);

  if (!res.ok) {
    throw new Error('Не удалось загрузить планировку этажа');
  }

  return res.json();
}