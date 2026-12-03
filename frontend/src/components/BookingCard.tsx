"use client";

// One booking in the "My Bookings" list, with a cancel button when allowed.

import Link from "next/link";
import { useState } from "react";

import Button from "@/components/ui/Button";
import StatusBadge from "@/components/ui/StatusBadge";
import { formatDateTime, formatPrice, formatTime } from "@/lib/format";
import type { Booking } from "@/types";

type Props = { booking: Booking; onCancel?: (booking: Booking) => Promise<void> };

export function canCustomerCancel(booking: Booking) {
  // Same rule as the backend: PENDING or CONFIRMED, and not started yet
  return ["PENDING", "CONFIRMED"].includes(booking.status) && new Date(booking.start_time) > new Date();
}

export default function BookingCard({ booking, onCancel }: Props) {
  const [confirming, setConfirming] = useState(false); // "Are you sure?" step
  const [cancelling, setCancelling] = useState(false);

  async function handleCancel() {
    if (!onCancel) return;
    setCancelling(true);
    try {
      await onCancel(booking);
    } finally {
      setCancelling(false);
      setConfirming(false);
    }
  }

  return (
    <div className="flex flex-col gap-3 rounded-lg border border-slate-200 bg-white p-5 shadow-sm sm:flex-row sm:items-center sm:justify-between">
      <div>
        <div className="flex items-center gap-3">
          <Link href={`/bookings/${booking.id}`} className="font-semibold text-slate-900 hover:text-indigo-600">
            {booking.service.name}
          </Link>
          <StatusBadge status={booking.status} />
        </div>
        <p className="mt-1 text-sm text-slate-500">
          {formatDateTime(booking.start_time)} – {formatTime(booking.end_time)} · {formatPrice(booking.price_at_booking)}
        </p>
      </div>

      <div className="flex items-center gap-2">
        <Link href={`/bookings/${booking.id}`} className="text-sm text-indigo-600 hover:underline">
          Details
        </Link>
        {onCancel && canCustomerCancel(booking) && !confirming && (
          <Button variant="secondary" onClick={() => setConfirming(true)}>
            Cancel
          </Button>
        )}
        {confirming && (
          <>
            <span className="text-sm text-slate-600">Cancel this booking?</span>
            <Button variant="danger" loading={cancelling} onClick={handleCancel}>
              Yes, cancel
            </Button>
            <Button variant="secondary" onClick={() => setConfirming(false)}>
              No
            </Button>
          </>
        )}
      </div>
    </div>
  );
}
