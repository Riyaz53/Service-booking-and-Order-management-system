// One place for every call to the backend.
// It adds the login token, turns errors into readable messages,
// and logs the user out if the token has expired (401).

import type {
  AdminStats,
  Booking,
  BookingStatus,
  Page,
  Role,
  Service,
  TokenResponse,
  User,
  UserWithStats,
} from "@/types";

export const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const TOKEN_KEY = "access_token";

export const tokenStorage = {
  get: () => (typeof window === "undefined" ? null : localStorage.getItem(TOKEN_KEY)),
  set: (token: string) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

// Error with the HTTP status, so pages can react to e.g. 404 or 409
export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

// The backend sends {"detail": "message"}, or for 422 a list of field errors
function readErrorMessage(body: unknown): string {
  const detail = (body as { detail?: unknown })?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((err: { loc?: string[]; msg?: string }) => {
        const field = err.loc?.[err.loc.length - 1];
        return field && field !== "body" ? `${field}: ${err.msg}` : err.msg;
      })
      .join(". ");
  }
  return "Something went wrong";
}

type QueryParams = Record<string, string | number | boolean | undefined | null>;

// Turns {search: "ac", page: 1, status: ""} into "?search=ac&page=1" (empty values skipped)
function buildQuery(params?: QueryParams): string {
  if (!params) return "";
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") query.set(key, String(value));
  });
  const text = query.toString();
  return text ? `?${text}` : "";
}

async function request<T>(path: string, options: { method?: string; body?: unknown } = {}): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  const token = tokenStorage.get();
  if (token) headers.Authorization = `Bearer ${token}`;

  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method: options.method || "GET",
      headers,
      body: options.body ? JSON.stringify(options.body) : undefined,
    });
  } catch {
    throw new ApiError(0, "Cannot reach the server. Please check your connection.");
  }

  // Token expired or invalid: tell the app to log out
  if (response.status === 401 && token) {
    tokenStorage.clear();
    window.dispatchEvent(new Event("auth:logout"));
  }

  if (response.status === 204) return undefined as T;

  const body = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(response.status, readErrorMessage(body));
  return body as T;
}

// ---------- Auth ----------
export const authApi = {
  login: (email: string, password: string) =>
    request<TokenResponse>("/api/v1/auth/login", { method: "POST", body: { email, password } }),
  register: (full_name: string, email: string, password: string) =>
    request<User>("/api/v1/auth/register", { method: "POST", body: { full_name, email, password } }),
  me: () => request<User>("/api/v1/auth/me"),
};

// ---------- Services ----------
export type ServiceInput = {
  name: string;
  description: string | null;
  price: string;
  duration_minutes: number;
  is_active?: boolean;
};

export const servicesApi = {
  list: (params: QueryParams) => request<Page<Service>>(`/api/v1/services${buildQuery(params)}`),
  get: (id: number) => request<Service>(`/api/v1/services/${id}`),
  create: (data: ServiceInput) => request<Service>("/api/v1/services", { method: "POST", body: data }),
  update: (id: number, data: Partial<ServiceInput>) =>
    request<Service>(`/api/v1/services/${id}`, { method: "PATCH", body: data }),
  deactivate: (id: number) => request<void>(`/api/v1/services/${id}`, { method: "DELETE" }),
};

// ---------- Bookings (customer) ----------
export const bookingsApi = {
  create: (service_id: number, start_time: string, notes: string | null) =>
    request<Booking>("/api/v1/bookings", { method: "POST", body: { service_id, start_time, notes } }),
  mine: (params: QueryParams) => request<Page<Booking>>(`/api/v1/bookings/me${buildQuery(params)}`),
  get: (id: number) => request<Booking>(`/api/v1/bookings/${id}`),
  cancel: (id: number) => request<Booking>(`/api/v1/bookings/${id}/cancel`, { method: "POST" }),
};

// ---------- Admin ----------
export const adminApi = {
  stats: () => request<AdminStats>("/api/v1/admin/stats"),
  services: (params: QueryParams) => request<Page<Service>>(`/api/v1/admin/services${buildQuery(params)}`),
  bookings: (params: QueryParams) => request<Page<Booking>>(`/api/v1/admin/bookings${buildQuery(params)}`),
  updateBookingStatus: (id: number, status: BookingStatus) =>
    request<Booking>(`/api/v1/admin/bookings/${id}/status`, { method: "PATCH", body: { status } }),
  users: (params: QueryParams & { role?: Role | "" }) =>
    request<Page<UserWithStats>>(`/api/v1/admin/users${buildQuery(params)}`),
};
