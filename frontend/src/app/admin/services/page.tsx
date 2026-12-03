"use client";

// Admin service management: list (incl. inactive), create, edit, deactivate, re-activate.

import { useState } from "react";

import ServiceForm from "@/components/ServiceForm";
import Button from "@/components/ui/Button";
import { Card, PageHeader } from "@/components/ui/Card";
import { Input, Select } from "@/components/ui/FormFields";
import Pagination from "@/components/ui/Pagination";
import { EmptyState, ErrorMessage, Spinner, SuccessMessage } from "@/components/ui/States";
import { adminApi, servicesApi, type ServiceInput } from "@/lib/api";
import { formatDuration, formatPrice } from "@/lib/format";
import { useApi } from "@/lib/use-api";
import type { Service } from "@/types";

export default function AdminServicesPage() {
  const [search, setSearch] = useState("");
  const [appliedSearch, setAppliedSearch] = useState("");
  const [activeFilter, setActiveFilter] = useState(""); // "", "true" or "false"
  const [page, setPage] = useState(1);
  // null = form closed, "new" = creating, a Service = editing that service
  const [editing, setEditing] = useState<Service | "new" | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const { data, loading, error, reload } = useApi(
    () => adminApi.services({ search: appliedSearch, is_active: activeFilter, page, size: 10 }),
    [appliedSearch, activeFilter, page],
  );

  async function handleSave(input: ServiceInput) {
    if (editing === "new") {
      await servicesApi.create(input);
      setMessage(`"${input.name}" was created.`);
    } else if (editing) {
      await servicesApi.update(editing.id, input);
      setMessage(`"${input.name}" was updated.`);
    }
    setEditing(null);
    reload();
  }

  async function toggleActive(service: Service) {
    setMessage(null);
    setActionError(null);
    try {
      if (service.is_active) {
        await servicesApi.deactivate(service.id); // soft delete
        setMessage(`"${service.name}" was deactivated. Customers can no longer see or book it.`);
      } else {
        await servicesApi.update(service.id, { is_active: true });
        setMessage(`"${service.name}" is active again.`);
      }
      reload();
    } catch (err) {
      setActionError((err as Error).message);
    }
  }

  return (
    <div>
      <PageHeader
        title="Manage services"
        subtitle="Create services and manage prices and availability."
        action={
          !editing && (
            <Button
              onClick={() => {
                setMessage(null);
                setEditing("new");
              }}
            >
              Add service
            </Button>
          )
        }
      />

      {editing && (
        <Card className="mb-6">
          <h2 className="mb-4 font-semibold text-slate-900">{editing === "new" ? "New service" : `Edit ${editing.name}`}</h2>
          <ServiceForm
            key={editing === "new" ? "new" : editing.id}
            initial={editing === "new" ? undefined : editing}
            onSubmit={handleSave}
            onCancel={() => setEditing(null)}
          />
        </Card>
      )}

      <div className="mb-4 space-y-2">
        {message && <SuccessMessage message={message} />}
        {actionError && <ErrorMessage message={actionError} />}
      </div>

      <form
        className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-end"
        onSubmit={(e) => {
          e.preventDefault();
          setAppliedSearch(search.trim());
          setPage(1);
        }}
      >
        <div className="sm:w-72">
          <Input label="Search" placeholder="Service name" value={search} onChange={(e) => setSearch(e.target.value)} />
        </div>
        <div className="sm:w-48">
          <Select
            label="Availability"
            value={activeFilter}
            onChange={(e) => {
              setActiveFilter(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All</option>
            <option value="true">Active</option>
            <option value="false">Inactive</option>
          </Select>
        </div>
        <Button type="submit" variant="secondary">
          Search
        </Button>
      </form>

      {loading && <Spinner />}
      {error && <ErrorMessage message={error} onRetry={reload} />}
      {!loading && !error && data && data.items.length === 0 && <EmptyState title="No services found" />}
      {!loading && !error && data && data.items.length > 0 && (
        <>
          {/* overflow-x-auto lets the table scroll sideways on small screens */}
          <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-slate-500">
                <tr>
                  <th className="px-4 py-3 font-medium">Name</th>
                  <th className="px-4 py-3 font-medium">Price</th>
                  <th className="px-4 py-3 font-medium">Duration</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.items.map((service) => (
                  <tr key={service.id} className={service.is_active ? "" : "bg-slate-50 text-slate-500"}>
                    <td className="px-4 py-3 font-medium">{service.name}</td>
                    <td className="px-4 py-3">{formatPrice(service.price)}</td>
                    <td className="px-4 py-3">{formatDuration(service.duration_minutes)}</td>
                    <td className="px-4 py-3">
                      <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${service.is_active ? "bg-green-100 text-green-800" : "bg-slate-200 text-slate-600"}`}>
                        {service.is_active ? "Active" : "Inactive"}
                      </span>
                    </td>
                    <td className="space-x-3 whitespace-nowrap px-4 py-3 text-right">
                      <button
                        className="text-indigo-600 hover:underline"
                        onClick={() => {
                          setMessage(null);
                          setEditing(service);
                        }}
                      >
                        Edit
                      </button>
                      <button className={service.is_active ? "text-red-600 hover:underline" : "text-green-700 hover:underline"} onClick={() => toggleActive(service)}>
                        {service.is_active ? "Deactivate" : "Activate"}
                      </button>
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
