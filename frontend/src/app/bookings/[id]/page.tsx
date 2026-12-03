import { Suspense } from "react";

import ProtectedRoute from "@/components/ProtectedRoute";
import { Spinner } from "@/components/ui/States";

import BookingDetail from "./BookingDetail";

// Any logged-in user. The backend decides if they may see this booking
// (owner or admin); others get "Booking not found".
export default function BookingDetailPage() {
  return (
    <Suspense fallback={<Spinner />}>
      <ProtectedRoute>
        <BookingDetail />
      </ProtectedRoute>
    </Suspense>
  );
}
