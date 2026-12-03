"use client";

// Admin dashboard: counts from GET /admin/stats.

import Link from "next/link";

import { Card, PageHeader } from "@/components/ui/Card";
import { ErrorMessage, Spinner } from "@/components/ui/States";
import StatusBadge from "@/components/ui/StatusBadge";
import { adminApi } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import type { BookingStatus } from "@/types";

const STATUS_ORDER: BookingStatus[] = ["PENDING", "CONFIRMED", "IN_PROGRESS", "COMPLETED", "CANCELLED"];

export default function AdminDashboardPage() {
  const { data: stats, loading, error, reload } = useApi(() => adminApi.stats(), []);

  return (
    <div>
      <PageHeader title="Admin dashboard" subtitle="Overview of services and bookings." />

      {loading && <Spinner />}
      {error && <ErrorMessage message={error} onRetry={reload} />}
      {stats && !loading && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard label="Total bookings" value={stats.total_bookings} />
            <StatCard label="Today's bookings" value={stats.todays_bookings} />
            <StatCard label="Upcoming (pending + confirmed)" value={stats.upcoming_bookings} />
            <StatCard label="Customers" value={stats.total_customers} />
          </div>

          <div className="mt-6 grid gap-4 lg:grid-cols-2">
            <Card>
              <h2 className="font-semibold text-slate-900">Bookings by status</h2>
              <ul className="mt-4 space-y-3">
                {STATUS_ORDER.map((status) => (
                  <li key={status} className="flex items-center justify-between">
                    <StatusBadge status={status} />
                    <Link href={`/admin/bookings?status=${status}`} className="font-medium text-slate-900 hover:text-indigo-600">
                      {stats.bookings_by_status[status]}
                    </Link>
                  </li>
                ))}
              </ul>
            </Card>
            <Card>
              <h2 className="font-semibold text-slate-900">Services</h2>
              <p className="mt-4 text-sm text-slate-600">
                {stats.active_services} active out of {stats.total_services} total.
              </p>
              <div className="mt-6 flex flex-wrap gap-3">
                <Link href="/admin/services" className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700">
                  Manage services
                </Link>
                <Link href="/admin/bookings" className="rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50">
                  Manage bookings
                </Link>
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}

function StatCard({ label, value }: { label: string; value: number }) {
  return (
    <Card className="p-5">
      <p className="text-sm text-slate-500">{label}</p>
      <p className="mt-1 text-3xl font-semibold text-slate-900">{value}</p>
    </Card>
  );
}
