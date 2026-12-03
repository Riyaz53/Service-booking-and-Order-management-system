"use client";

// Service listing: search, price filter, sorting and pagination. Open to everyone.

import { useState } from "react";

import ServiceCard from "@/components/ServiceCard";
import Button from "@/components/ui/Button";
import { PageHeader } from "@/components/ui/Card";
import { Input, Select } from "@/components/ui/FormFields";
import Pagination from "@/components/ui/Pagination";
import { EmptyState, ErrorMessage, Spinner } from "@/components/ui/States";
import { servicesApi } from "@/lib/api";
import { useApi } from "@/lib/use-api";

// "sort_by:order" pairs for the sort dropdown
const SORT_OPTIONS = [
  { value: "created_at:desc", label: "Newest" },
  { value: "price:asc", label: "Price: low to high" },
  { value: "price:desc", label: "Price: high to low" },
  { value: "name:asc", label: "Name: A to Z" },
];

export default function ServicesPage() {
  // What the user is typing
  const [search, setSearch] = useState("");
  const [minPrice, setMinPrice] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  // What is actually sent to the API (updated when "Apply" is pressed)
  const [filters, setFilters] = useState({ search: "", min_price: "", max_price: "" });
  const [sort, setSort] = useState("created_at:desc");
  const [page, setPage] = useState(1);
  const [formError, setFormError] = useState<string | null>(null);

  const [sortBy, order] = sort.split(":");
  const { data, loading, error, reload } = useApi(
    () => servicesApi.list({ ...filters, sort_by: sortBy, order, page, size: 9 }),
    [filters.search, filters.min_price, filters.max_price, sortBy, order, page],
  );

  function applyFilters(event: React.FormEvent) {
    event.preventDefault();
    if (minPrice && maxPrice && Number(minPrice) > Number(maxPrice)) {
      setFormError("Minimum price cannot be more than maximum price");
      return;
    }
    setFormError(null);
    setFilters({ search: search.trim(), min_price: minPrice, max_price: maxPrice });
    setPage(1); // new filters start from the first page
  }

  function clearFilters() {
    setSearch("");
    setMinPrice("");
    setMaxPrice("");
    setFormError(null);
    setFilters({ search: "", min_price: "", max_price: "" });
    setPage(1);
  }

  return (
    <div>
      <PageHeader title="Services" subtitle="Find the service you need and book a time." />

      <form onSubmit={applyFilters} className="mb-6 grid gap-3 rounded-lg border border-slate-200 bg-white p-4 sm:grid-cols-6 sm:items-end">
        <div className="sm:col-span-2">
          <Input label="Search" placeholder="e.g. cleaning" value={search} onChange={(e) => setSearch(e.target.value)} />
        </div>
        <Input label="Min price" type="number" min="0" value={minPrice} onChange={(e) => setMinPrice(e.target.value)} />
        <Input label="Max price" type="number" min="0" value={maxPrice} onChange={(e) => setMaxPrice(e.target.value)} />
        <Select
          label="Sort by"
          value={sort}
          onChange={(e) => {
            setSort(e.target.value);
            setPage(1);
          }}
        >
          {SORT_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </Select>
        <div className="flex gap-2">
          <Button type="submit">Apply</Button>
          <Button type="button" variant="secondary" onClick={clearFilters}>
            Clear
          </Button>
        </div>
        {formError && <p className="text-sm text-red-600 sm:col-span-6">{formError}</p>}
      </form>

      {loading && <Spinner text="Loading services..." />}
      {error && <ErrorMessage message={error} onRetry={reload} />}
      {!loading && !error && data && data.items.length === 0 && (
        <EmptyState title="No services found" message="Try a different search or clear the filters." />
      )}
      {!loading && !error && data && data.items.length > 0 && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {data.items.map((service) => (
              <ServiceCard key={service.id} service={service} />
            ))}
          </div>
          <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />
        </>
      )}
    </div>
  );
}
