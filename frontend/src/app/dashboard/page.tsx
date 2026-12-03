"use client";

// Customer dashboard: a few counts and the latest bookings.

import Link from "next/link";

import BookingCard from "@/components/BookingCard";
import ProtectedRoute from "@/components/ProtectedRoute";
import { Card, PageHeader } from "@/components/ui/Card";
import { EmptyState, ErrorMessage, Spinner } from "@/components/ui/States";
import { bookingsApi } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { useApi } from "@/lib/use-api";

function Dashboard() {
  const { user } = useAuth();

  // Several small requests at the same time; "total" of each page gives the count
  const { data, loading, error, reload } = useApi(async () => {
    const [latest, pending, confirmed, completed] = await Promise.all([
      bookingsApi.mine({ size: 5 }),
      bookingsApi.mine({ status: "PENDING", size: 1 }),
      bookingsApi.mine({ status: "CONFIRMED", size: 1 }),
      bookingsApi.mine({ status: "COMPLETED", size: 1 }),
    ]);
    return { latest, pending: pending.total, confirmed: confirmed.total, completed: completed.total };
  }, []);

  return (
    <div>
      <PageHeader
        title={`Hello, ${user?.full_name.split(" ")[0]}`}
        subtitle="Here is a quick look at your bookings."
        action={
          <Link href="/services" className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700">
            Book a service
          </Link>
        }
      />

      {loading && <Spinner />}
      {error && <ErrorMessage message={error} onRetry={reload} />}
      {data && !loading && (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <StatCard label="Waiting for confirmation" value={data.pending} />
            <StatCard label="Confirmed" value={data.confirmed} />
            <StatCard label="Completed" value={data.completed} />
          </div>

          <div className="mt-8 flex items-center justify-between">
            <h2 className="text-lg font-semibold text-slate-900">Latest bookings</h2>
            <Link href="/bookings" className="text-sm text-indigo-600 hover:underline">
              View all
            </Link>
          </div>
          <div className="mt-4 space-y-3">
            {data.latest.items.length === 0 ? (
              <EmptyState title="No bookings yet" message="Book your first service to see it here." />
            ) : (
              data.latest.items.map((booking) => <BookingCard key={booking.id} booking={booking} />)
            )}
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

export default function DashboardPage() {
  return (
    <ProtectedRoute role="CUSTOMER">
      <Dashboard />
    </ProtectedRoute>
  );
}
