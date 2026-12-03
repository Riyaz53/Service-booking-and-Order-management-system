// Formatting helpers. All times are shown in Nepal time, like the backend rules.

import type { BookingStatus } from "@/types";

export const NEPAL_TIMEZONE = "Asia/Kathmandu";
export const NEPAL_OFFSET = "+05:45";

// "1499.00" -> "Rs. 1,499.00"
export function formatPrice(value: string | number) {
  return `Rs. ${Number(value).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

// "2026-12-04T04:15:00Z" -> "4 Dec 2026, 10:00"
export function formatDateTime(iso: string) {
  return new Intl.DateTimeFormat("en-GB", {
    timeZone: NEPAL_TIMEZONE,
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(new Date(iso));
}

export function formatTime(iso: string) {
  return new Intl.DateTimeFormat("en-GB", {
    timeZone: NEPAL_TIMEZONE,
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(new Date(iso));
}

export function formatDuration(minutes: number) {
  if (minutes < 60) return `${minutes} min`;
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  return rest ? `${hours} h ${rest} min` : `${hours} h`;
}

// Today's date in Nepal as "YYYY-MM-DD" (for date inputs)
export function nepalToday(addDays = 0) {
  const date = new Date(Date.now() + addDays * 24 * 60 * 60 * 1000);
  // en-CA formats dates as YYYY-MM-DD
  return new Intl.DateTimeFormat("en-CA", { timeZone: NEPAL_TIMEZONE }).format(date);
}

export const STATUS_LABELS: Record<BookingStatus, string> = {
  PENDING: "Pending",
  CONFIRMED: "Confirmed",
  IN_PROGRESS: "In progress",
  COMPLETED: "Completed",
  CANCELLED: "Cancelled",
};

// Same rules as the backend, only used to show valid options in the UI.
// The backend still checks every change.
export const NEXT_STATUSES: Record<BookingStatus, BookingStatus[]> = {
  PENDING: ["CONFIRMED", "CANCELLED"],
  CONFIRMED: ["IN_PROGRESS", "CANCELLED"],
  IN_PROGRESS: ["COMPLETED"],
  COMPLETED: [],
  CANCELLED: [],
};
