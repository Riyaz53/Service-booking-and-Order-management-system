// TypeScript types that match the backend API responses.

export type Role = "CUSTOMER" | "ADMIN";

export type BookingStatus = "PENDING" | "CONFIRMED" | "IN_PROGRESS" | "COMPLETED" | "CANCELLED";

export interface User {
  id: number;
  full_name: string;
  email: string;
  role: Role;
  is_active: boolean;
  created_at: string;
}

export interface UserWithStats extends User {
  booking_count: number;
}

export interface Service {
  id: number;
  name: string;
  description: string | null;
  price: string; // money comes as a string like "599.00" so no precision is lost
  duration_minutes: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Booking {
  id: number;
  status: BookingStatus;
  start_time: string;
  end_time: string;
  notes: string | null;
  price_at_booking: string;
  service: { id: number; name: string; duration_minutes: number };
  user: { id: number; full_name: string; email: string };
  created_at: string;
  updated_at: string;
}

// Every list endpoint returns this shape
export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface AdminStats {
  total_customers: number;
  total_services: number;
  active_services: number;
  total_bookings: number;
  todays_bookings: number;
  upcoming_bookings: number;
  bookings_by_status: Record<BookingStatus, number>;
}
