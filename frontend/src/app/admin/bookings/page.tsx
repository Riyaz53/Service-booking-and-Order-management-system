import { Suspense } from "react";

import { Spinner } from "@/components/ui/States";

import AdminBookings from "./AdminBookings";

// AdminBookings reads ?status= from the URL (links from the dashboard), so it needs Suspense
export default function AdminBookingsPage() {
  return (
    <Suspense fallback={<Spinner />}>
      <AdminBookings />
    </Suspense>
  );
}
