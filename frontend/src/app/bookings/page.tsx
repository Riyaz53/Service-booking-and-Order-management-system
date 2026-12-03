"use client";

// My Bookings: the customer's bookings with a status filter and cancel option.

import Link from "next/link";
import { useState } from "react";

import BookingCard from "@/components/BookingCard";
import ProtectedRoute from "@/components/ProtectedRoute";
import { PageHeader } from "@/components/ui/Card";
import Pagination from "@/components/ui/Pagination";
import { EmptyState, ErrorMessage, Spinner, SuccessMessage } from "@/components/ui/States";
import { bookingsApi } from "@/lib/api";
import { STATUS_LABELS } from "@/lib/format";
import { useApi } from "@/lib/use-api";
import type { Booking, BookingStatus } from "@/types";

const FILTERS: (BookingStatus | "")[] = ["", "PENDING", "CONFIRMED", "IN_PROGRESS", "COMPLETED", "CANCELLED"];

function MyBookings() {
  const [status, setStatus] = useState<BookingStatus | "">("");
  const [page, setPage] = useState(1);
  const [message, setMessage] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const { data, loading, error, reload } = useApi(() => bookingsApi.mine({ status, page, size: 10 }), [status, page]);

  async function handleCancel(booking: Booking) {
    setMessage(null);
    setActionError(null);
    try {
      await bookingsApi.cancel(booking.id);
      setMessage(`Your ${booking.service.name} booking was cancelled.`);
      reload();
    } catch (err) {
      setActionError((err as Error).message);
    }
  }

  return (
    <div>
      <PageHeader title="My bookings" subtitle="Track and manage your bookings." />

      {/* Status filter tabs */}
      <div className="mb-6 flex flex-wrap gap-2">
        {FILTERS.map((value) => (
          <button
            key={value || "all"}
            onClick={() => {
              setStatus(value);
              setPage(1);
            }}
            className={`rounded-full px-3 py-1 text-sm ${status === value ? "bg-indigo-600 text-white" : "border border-slate-300 bg-white text-slate-600 hover:bg-slate-50"}`}
          >
            {value ? STATUS_LABELS[value] : "All"}
          </button>
        ))}
      </div>

      <div className="mb-4 space-y-2">
        {message && <SuccessMessage message={message} />}
        {actionError && <ErrorMessage message={actionError} />}
      </div>

      {loading && <Spinner text="Loading bookings..." />}
      {error && <ErrorMessage message={error} onRetry={reload} />}
      {!loading && !error && data && data.items.length === 0 && (
        <EmptyState
          title={status ? `No ${STATUS_LABELS[status].toLowerCase()} bookings` : "No bookings yet"}
          action={
            <Link href="/services" className="text-sm font-medium text-indigo-600 hover:underline">
              Browse services
            </Link>
          }
        />
      )}
      {!loading && !error && data && data.items.length > 0 && (
        <>
          <div className="space-y-3">
            {data.items.map((booking) => (
              <BookingCard key={booking.id} booking={booking} onCancel={handleCancel} />
            ))}
          </div>
          <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />
        </>
      )}
    </div>
  );
}

export default function MyBookingsPage() {
  return (
    <ProtectedRoute role="CUSTOMER">
      <MyBookings />
    </ProtectedRoute>
  );
}
