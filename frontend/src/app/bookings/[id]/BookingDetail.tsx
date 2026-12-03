"use client";

// Booking details. Customers can cancel (when allowed); admins can change the status.

import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { useState } from "react";

import { canCustomerCancel } from "@/components/BookingCard";
import Button from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Select } from "@/components/ui/FormFields";
import { EmptyState, ErrorMessage, Spinner, SuccessMessage } from "@/components/ui/States";
import StatusBadge from "@/components/ui/StatusBadge";
import { adminApi, bookingsApi } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { formatDateTime, formatDuration, formatPrice, formatTime, NEXT_STATUSES, STATUS_LABELS } from "@/lib/format";
import { useApi } from "@/lib/use-api";
import type { BookingStatus } from "@/types";

export default function BookingDetail() {
  const { id } = useParams<{ id: string }>();
  const justCreated = useSearchParams().get("created") === "1";
  const { user } = useAuth();
  const { data: booking, loading, error, reload, setData } = useApi(() => bookingsApi.get(Number(id)), [id]);

  const [newStatus, setNewStatus] = useState<BookingStatus | "">("");
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  if (loading) return <Spinner />;
  if (error) {
    return error === "Booking not found" ? (
      <EmptyState title="Booking not found" action={<Link href="/" className="text-indigo-600 hover:underline">Go home</Link>} />
    ) : (
      <ErrorMessage message={error} onRetry={reload} />
    );
  }
  if (!booking) return null;

  const isAdmin = user?.role === "ADMIN";
  const nextStatuses = NEXT_STATUSES[booking.status];

  async function runAction(action: () => Promise<typeof booking>, successText: string) {
    setSaving(true);
    setMessage(null);
    setActionError(null);
    try {
      const updated = await action();
      if (updated) setData(updated);
      setMessage(successText);
      setNewStatus("");
    } catch (err) {
      setActionError((err as Error).message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <Link href={isAdmin ? "/admin/bookings" : "/bookings"} className="text-sm text-indigo-600 hover:underline">
        ← Back to bookings
      </Link>

      {justCreated && !message && <SuccessMessage message="Booking created! It is pending until the team confirms it." />}
      {message && <SuccessMessage message={message} />}
      {actionError && <ErrorMessage message={actionError} />}

      <Card>
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-sm text-slate-500">Booking #{booking.id}</p>
            <h1 className="text-xl font-semibold text-slate-900">{booking.service.name}</h1>
          </div>
          <StatusBadge status={booking.status} />
        </div>

        <dl className="mt-6 grid gap-4 text-sm sm:grid-cols-2">
          <Detail label="When" value={`${formatDateTime(booking.start_time)} – ${formatTime(booking.end_time)}`} />
          <Detail label="Duration" value={formatDuration(booking.service.duration_minutes)} />
          <Detail label="Price" value={formatPrice(booking.price_at_booking)} />
          <Detail label="Booked on" value={formatDateTime(booking.created_at)} />
          {isAdmin && <Detail label="Customer" value={`${booking.user.full_name} (${booking.user.email})`} />}
          <div className="sm:col-span-2">
            <Detail label="Notes" value={booking.notes || "—"} />
          </div>
        </dl>

        {/* Customer: cancel */}
        {!isAdmin && canCustomerCancel(booking) && (
          <div className="mt-6 border-t border-slate-100 pt-6">
            <Button variant="danger" loading={saving} onClick={() => runAction(() => bookingsApi.cancel(booking.id), "Booking cancelled.")}>
              Cancel booking
            </Button>
          </div>
        )}

        {/* Admin: change status (only valid next statuses are offered) */}
        {isAdmin && (
          <div className="mt-6 border-t border-slate-100 pt-6">
            {nextStatuses.length === 0 ? (
              <p className="text-sm text-slate-500">This booking is {STATUS_LABELS[booking.status].toLowerCase()} and can no longer be changed.</p>
            ) : (
              <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
                <div className="sm:w-64">
                  <Select label="Change status to" value={newStatus} onChange={(e) => setNewStatus(e.target.value as BookingStatus)}>
                    <option value="">Choose...</option>
                    {nextStatuses.map((status) => (
                      <option key={status} value={status}>
                        {STATUS_LABELS[status]}
                      </option>
                    ))}
                  </Select>
                </div>
                <Button
                  disabled={!newStatus}
                  loading={saving}
                  onClick={() => newStatus && runAction(() => adminApi.updateBookingStatus(booking.id, newStatus), `Status changed to ${STATUS_LABELS[newStatus]}.`)}
                >
                  Update status
                </Button>
              </div>
            )}
          </div>
        )}
      </Card>
    </div>
  );
}

function Detail({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-slate-500">{label}</dt>
      <dd className="mt-0.5 font-medium text-slate-900">{value}</dd>
    </div>
  );
}
