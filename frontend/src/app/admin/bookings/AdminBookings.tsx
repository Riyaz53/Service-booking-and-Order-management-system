"use client";

// Admin booking management: filter by status, service and date; change status in the table.

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useState } from "react";

import Button from "@/components/ui/Button";
import { PageHeader } from "@/components/ui/Card";
import { Input, Select } from "@/components/ui/FormFields";
import Pagination from "@/components/ui/Pagination";
import { EmptyState, ErrorMessage, Spinner, SuccessMessage } from "@/components/ui/States";
import StatusBadge from "@/components/ui/StatusBadge";
import { adminApi } from "@/lib/api";
import { formatDateTime, formatPrice, NEXT_STATUSES, STATUS_LABELS } from "@/lib/format";
import { useApi } from "@/lib/use-api";
import type { Booking, BookingStatus } from "@/types";

const STATUSES: BookingStatus[] = ["PENDING", "CONFIRMED", "IN_PROGRESS", "COMPLETED", "CANCELLED"];

export default function AdminBookings() {
  const initialStatus = (useSearchParams().get("status") as BookingStatus | null) ?? "";
  const [status, setStatus] = useState<BookingStatus | "">(initialStatus);
  const [serviceId, setServiceId] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [sort, setSort] = useState("start_time:desc");
  const [page, setPage] = useState(1);
  const [message, setMessage] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [updatingId, setUpdatingId] = useState<number | null>(null);

  const [sortBy, order] = sort.split(":");
  const dateError = dateFrom && dateTo && dateFrom > dateTo ? "'From' date must be before 'To' date" : null;

  // All services (active and inactive) for the service filter dropdown
  const { data: services } = useApi(() => adminApi.services({ size: 100, sort_by: "name", order: "asc" }), []);

  const { data, loading, error, reload, setData } = useApi(
    () =>
      dateError
        ? Promise.reject(new Error(dateError))
        : adminApi.bookings({ status, service_id: serviceId, date_from: dateFrom, date_to: dateTo, sort_by: sortBy, order, page, size: 10 }),
    [status, serviceId, dateFrom, dateTo, sortBy, order, page, dateError],
  );

  // Any filter change goes back to page 1
  function onFilter<T>(setter: (value: T) => void) {
    return (value: T) => {
      setter(value);
      setPage(1);
    };
  }

  async function changeStatus(booking: Booking, newStatus: BookingStatus) {
    setUpdatingId(booking.id);
    setMessage(null);
    setActionError(null);
    try {
      const updated = await adminApi.updateBookingStatus(booking.id, newStatus);
      // Update just this row instead of reloading the whole list
      if (data) setData({ ...data, items: data.items.map((b) => (b.id === updated.id ? updated : b)) });
      setMessage(`Booking #${booking.id} is now ${STATUS_LABELS[newStatus].toLowerCase()}.`);
    } catch (err) {
      setActionError((err as Error).message);
    } finally {
      setUpdatingId(null);
    }
  }

  function clearFilters() {
    setStatus("");
    setServiceId("");
    setDateFrom("");
    setDateTo("");
    setPage(1);
  }

  return (
    <div>
      <PageHeader title="Manage bookings" subtitle="All customer bookings. Dates are Nepal time." />

      <div className="mb-4 grid gap-3 rounded-lg border border-slate-200 bg-white p-4 sm:grid-cols-3 lg:grid-cols-6 lg:items-end">
        <Select label="Status" value={status} onChange={(e) => onFilter(setStatus)(e.target.value as BookingStatus | "")}>
          <option value="">All</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>
              {STATUS_LABELS[s]}
            </option>
          ))}
        </Select>
        <Select label="Service" value={serviceId} onChange={(e) => onFilter(setServiceId)(e.target.value)}>
          <option value="">All services</option>
          {services?.items.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name}
            </option>
          ))}
        </Select>
        <Input label="From" type="date" value={dateFrom} onChange={(e) => onFilter(setDateFrom)(e.target.value)} />
        <Input label="To" type="date" value={dateTo} onChange={(e) => onFilter(setDateTo)(e.target.value)} />
        <Select label="Sort" value={sort} onChange={(e) => onFilter(setSort)(e.target.value)}>
          <option value="start_time:desc">Booking time: latest first</option>
          <option value="start_time:asc">Booking time: earliest first</option>
          <option value="created_at:desc">Recently created</option>
        </Select>
        <Button variant="secondary" onClick={clearFilters}>
          Clear filters
        </Button>
      </div>

      <div className="mb-4 space-y-2">
        {message && <SuccessMessage message={message} />}
        {actionError && <ErrorMessage message={actionError} />}
      </div>

      {loading && <Spinner text="Loading bookings..." />}
      {error && <ErrorMessage message={error} onRetry={dateError ? undefined : reload} />}
      {!loading && !error && data && data.items.length === 0 && <EmptyState title="No bookings match these filters" />}
      {!loading && !error && data && data.items.length > 0 && (
        <>
          <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-slate-500">
                <tr>
                  <th className="px-4 py-3 font-medium">#</th>
                  <th className="px-4 py-3 font-medium">Service</th>
                  <th className="px-4 py-3 font-medium">Customer</th>
                  <th className="px-4 py-3 font-medium">When</th>
                  <th className="px-4 py-3 font-medium">Price</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium">Change status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.items.map((booking) => (
                  <tr key={booking.id}>
                    <td className="px-4 py-3">
                      <Link href={`/bookings/${booking.id}`} className="text-indigo-600 hover:underline">
                        {booking.id}
                      </Link>
                    </td>
                    <td className="px-4 py-3 font-medium">{booking.service.name}</td>
                    <td className="px-4 py-3">
                      <div>{booking.user.full_name}</div>
                      <div className="text-xs text-slate-500">{booking.user.email}</div>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3">{formatDateTime(booking.start_time)}</td>
                    <td className="whitespace-nowrap px-4 py-3">{formatPrice(booking.price_at_booking)}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={booking.status} />
                    </td>
                    <td className="px-4 py-3">
                      {NEXT_STATUSES[booking.status].length === 0 ? (
                        <span className="text-xs text-slate-400">Final</span>
                      ) : (
                        <select
                          aria-label={`Change status of booking ${booking.id}`}
                          className="rounded-md border border-slate-300 px-2 py-1 text-sm"
                          value=""
                          disabled={updatingId === booking.id}
                          onChange={(e) => changeStatus(booking, e.target.value as BookingStatus)}
                        >
                          <option value="">{updatingId === booking.id ? "Saving..." : "Move to..."}</option>
                          {NEXT_STATUSES[booking.status].map((s) => (
                            <option key={s} value={s}>
                              {STATUS_LABELS[s]}
                            </option>
                          ))}
                        </select>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />
        </>
      )}
    </div>
  );
}
