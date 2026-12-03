import { Suspense } from "react";

import { Spinner } from "@/components/ui/States";

import ServiceDetail from "./ServiceDetail";

// The detail component reads the id from the URL, so it is wrapped in Suspense
// (required in this Next.js version for components that read dynamic URL params).
export default function ServiceDetailPage() {
  return (
    <Suspense fallback={<Spinner />}>
      <ServiceDetail />
    </Suspense>
  );
}
