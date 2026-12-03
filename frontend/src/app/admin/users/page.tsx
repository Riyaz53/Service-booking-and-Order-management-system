"use client";

// Admin users list (GET /admin/users), with search and role filter.

import { useState } from "react";

import Button from "@/components/ui/Button";
import { PageHeader } from "@/components/ui/Card";
import { Input, Select } from "@/components/ui/FormFields";
import Pagination from "@/components/ui/Pagination";
import { EmptyState, ErrorMessage, Spinner } from "@/components/ui/States";
import { adminApi } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { useApi } from "@/lib/use-api";
import type { Role } from "@/types";

export default function AdminUsersPage() {
  const [search, setSearch] = useState("");
  const [appliedSearch, setAppliedSearch] = useState("");
  const [role, setRole] = useState<Role | "">("");
  const [page, setPage] = useState(1);

  const { data, loading, error, reload } = useApi(
    () => adminApi.users({ search: appliedSearch, role, page, size: 10 }),
    [appliedSearch, role, page],
  );

  return (
    <div>
      <PageHeader title="Users" subtitle="Everyone registered in the system." />

      <form
        className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-end"
        onSubmit={(e) => {
          e.preventDefault();
          setAppliedSearch(search.trim());
          setPage(1);
        }}
      >
        <div className="sm:w-72">
          <Input label="Search" placeholder="Name or email" value={search} onChange={(e) => setSearch(e.target.value)} />
        </div>
        <div className="sm:w-48">
          <Select
            label="Role"
            value={role}
            onChange={(e) => {
              setRole(e.target.value as Role | "");
              setPage(1);
            }}
          >
            <option value="">All</option>
            <option value="CUSTOMER">Customers</option>
            <option value="ADMIN">Admins</option>
          </Select>
        </div>
        <Button type="submit" variant="secondary">
          Search
        </Button>
      </form>

      {loading && <Spinner />}
      {error && <ErrorMessage message={error} onRetry={reload} />}
      {!loading && !error && data && data.items.length === 0 && <EmptyState title="No users found" />}
      {!loading && !error && data && data.items.length > 0 && (
        <>
          <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-slate-500">
                <tr>
                  <th className="px-4 py-3 font-medium">Name</th>
                  <th className="px-4 py-3 font-medium">Email</th>
                  <th className="px-4 py-3 font-medium">Role</th>
                  <th className="px-4 py-3 font-medium">Bookings</th>
                  <th className="px-4 py-3 font-medium">Joined</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.items.map((user) => (
                  <tr key={user.id}>
                    <td className="px-4 py-3 font-medium">{user.full_name}</td>
                    <td className="px-4 py-3">{user.email}</td>
                    <td className="px-4 py-3">
                      <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${user.role === "ADMIN" ? "bg-indigo-100 text-indigo-800" : "bg-slate-100 text-slate-700"}`}>
                        {user.role === "ADMIN" ? "Admin" : "Customer"}
                      </span>
                    </td>
                    <td className="px-4 py-3">{user.booking_count}</td>
                    <td className="whitespace-nowrap px-4 py-3">{formatDateTime(user.created_at)}</td>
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
