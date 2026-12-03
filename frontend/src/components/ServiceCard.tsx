// One service in the services grid.

import Link from "next/link";

import { formatDuration, formatPrice } from "@/lib/format";
import type { Service } from "@/types";

export default function ServiceCard({ service }: { service: Service }) {
  return (
    <Link
      href={`/services/${service.id}`}
      className="flex flex-col rounded-lg border border-slate-200 bg-white p-5 shadow-sm transition hover:border-indigo-300 hover:shadow"
    >
      <h3 className="font-semibold text-slate-900">{service.name}</h3>
      <p className="mt-2 line-clamp-2 flex-1 text-sm text-slate-500">{service.description || "No description"}</p>
      <div className="mt-4 flex items-center justify-between text-sm">
        <span className="font-semibold text-indigo-600">{formatPrice(service.price)}</span>
        <span className="text-slate-500">{formatDuration(service.duration_minutes)}</span>
      </div>
    </Link>
  );
}
