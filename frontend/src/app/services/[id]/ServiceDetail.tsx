"use client";

import Link from "next/link";
import { useParams } from "next/navigation";

import { Card } from "@/components/ui/Card";
import { EmptyState, ErrorMessage, Spinner } from "@/components/ui/States";
import { servicesApi } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { formatDuration, formatPrice } from "@/lib/format";
import { useApi } from "@/lib/use-api";

export default function ServiceDetail() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const { data: service, loading, error, reload } = useApi(() => servicesApi.get(Number(id)), [id]);

  if (loading) return <Spinner />;
  if (error) {
    // 404 means the service doesn't exist or was deactivated
    return error === "Service not found" ? (
      <EmptyState title="Service not found" message="It may have been removed." action={<Link href="/services" className="text-indigo-600 hover:underline">Back to services</Link>} />
    ) : (
      <ErrorMessage message={error} onRetry={reload} />
    );
  }
  if (!service) return null;

  return (
    <div className="mx-auto max-w-2xl">
      <Link href="/services" className="text-sm text-indigo-600 hover:underline">
        ← All services
      </Link>
      <Card className="mt-4">
        <h1 className="text-2xl font-semibold text-slate-900">{service.name}</h1>
        <div className="mt-3 flex gap-6 text-sm">
          <span className="font-semibold text-indigo-600">{formatPrice(service.price)}</span>
          <span className="text-slate-500">Duration: {formatDuration(service.duration_minutes)}</span>
        </div>
        <p className="mt-4 whitespace-pre-line text-slate-600">{service.description || "No description."}</p>

        <div className="mt-6 border-t border-slate-100 pt-6">
          {!user && (
            <p className="text-sm text-slate-600">
              <Link href="/login" className="font-medium text-indigo-600 hover:underline">
                Log in
              </Link>{" "}
              as a customer to book this service.
            </p>
          )}
          {user?.role === "CUSTOMER" && (
            <Link href={`/services/${service.id}/book`} className="inline-block rounded-md bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-indigo-700">
              Book this service
            </Link>
          )}
          {user?.role === "ADMIN" && <p className="text-sm text-slate-500">Admins manage bookings; only customers can book.</p>}
        </div>
      </Card>
    </div>
  );
}
