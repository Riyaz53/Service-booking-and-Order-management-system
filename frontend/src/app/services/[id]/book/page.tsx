import { Suspense } from "react";

import ProtectedRoute from "@/components/ProtectedRoute";
import { Spinner } from "@/components/ui/States";

import BookingForm from "./BookingForm";

// Only customers can book
export default function BookServicePage() {
  return (
    <Suspense fallback={<Spinner />}>
      <ProtectedRoute role="CUSTOMER">
        <BookingForm />
      </ProtectedRoute>
    </Suspense>
  );
}
