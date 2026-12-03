"use client";

// Booking creation: pick a date and a start time, add optional notes.
// Times are Nepal time. The backend checks everything again (future, business hours, free slot).

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useState } from "react";

import Button from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input, Select, Textarea } from "@/components/ui/FormFields";
import { ErrorMessage, Spinner } from "@/components/ui/States";
import { bookingsApi, servicesApi } from "@/lib/api";
import { formatDuration, formatPrice, NEPAL_OFFSET, NEPAL_TIMEZONE, nepalToday } from "@/lib/format";
import { useApi } from "@/lib/use-api";

const OPEN_HOUR = 9;
const CLOSE_HOUR = 18;
const MAX_DAYS_AHEAD = 60;

// Start times every 30 minutes, so that the service still ends by closing time.
// e.g. a 60 min service: 09:00, 09:30, ... 17:00
function timeSlots(durationMinutes: number, date: string) {
  const slots: string[] = [];
  const nowInNepal = new Intl.DateTimeFormat("en-GB", { timeZone: NEPAL_TIMEZONE, hour: "2-digit", minute: "2-digit", hour12: false }).format(new Date());
  for (let minutes = OPEN_HOUR * 60; minutes + durationMinutes <= CLOSE_HOUR * 60; minutes += 30) {
    const time = `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;
    // For today, hide times that have already passed
    if (date === nepalToday() && time <= nowInNepal) continue;
    slots.push(time);
  }
  return slots;
}

export default function BookingForm() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { data: service, loading, error, reload } = useApi(() => servicesApi.get(Number(id)), [id]);

  const [date, setDate] = useState(nepalToday(1)); // tomorrow by default
  const [time, setTime] = useState("");
  const [notes, setNotes] = useState("");
  const [errors, setErrors] = useState<{ date?: string; time?: string; notes?: string }>({});
  const [serverError, setServerError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (loading) return <Spinner />;
  if (error) return <ErrorMessage message={error} onRetry={reload} />;
  if (!service) return null;

  const slots = date ? timeSlots(service.duration_minutes, date) : [];

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    const found: typeof errors = {};
    if (!date) found.date = "Choose a date";
    else if (date < nepalToday() || date > nepalToday(MAX_DAYS_AHEAD)) found.date = `Choose a date within the next ${MAX_DAYS_AHEAD} days`;
    if (!time) found.time = "Choose a start time";
    if (notes.length > 500) found.notes = "Notes can be at most 500 characters";
    setErrors(found);
    if (Object.keys(found).length) return;

    setSubmitting(true);
    setServerError(null);
    try {
      // e.g. "2026-12-10T10:00:00+05:45" (Nepal time)
      const startTime = `${date}T${time}:00${NEPAL_OFFSET}`;
      const booking = await bookingsApi.create(service!.id, startTime, notes.trim() || null);
      router.push(`/bookings/${booking.id}?created=1`);
    } catch (err) {
      // e.g. 409 "This time slot is already booked for this service"
      setServerError((err as Error).message);
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-xl">
      <Link href={`/services/${service.id}`} className="text-sm text-indigo-600 hover:underline">
        ← Back to service
      </Link>
      <Card className="mt-4">
        <h1 className="text-xl font-semibold text-slate-900">Book {service.name}</h1>
        <p className="mt-1 text-sm text-slate-500">
          {formatPrice(service.price)} · {formatDuration(service.duration_minutes)} · Open {OPEN_HOUR}:00–{CLOSE_HOUR}:00 Nepal time
        </p>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4" noValidate>
          {serverError && <ErrorMessage message={serverError} />}
          <Input
            label="Date"
            type="date"
            min={nepalToday()}
            max={nepalToday(MAX_DAYS_AHEAD)}
            value={date}
            onChange={(e) => {
              setDate(e.target.value);
              setTime(""); // available times depend on the date
            }}
            error={errors.date}
          />
          <Select label="Start time" value={time} onChange={(e) => setTime(e.target.value)} error={errors.time}>
            <option value="">{slots.length ? "Choose a time" : "No times left on this date"}</option>
            {slots.map((slot) => (
              <option key={slot} value={slot}>
                {slot}
              </option>
            ))}
          </Select>
          <Textarea
            label="Notes (optional)"
            placeholder="e.g. Please call before arriving"
            maxLength={500}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            error={errors.notes}
          />
          <Button type="submit" loading={submitting} className="w-full">
            Confirm booking
          </Button>
        </form>
      </Card>
    </div>
  );
}
