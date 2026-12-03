"use client";

// Wraps pages that need a login (and optionally a role).
// - not logged in    -> sent to /login
// - wrong role       -> sent to their own home page
// This is only for a nice user experience. The real security is in the backend,
// which checks the token and role on every request.

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { Spinner } from "@/components/ui/States";
import { homeFor, useAuth } from "@/lib/auth-context";
import type { Role } from "@/types";

type Props = { children: React.ReactNode; role?: Role };

export default function ProtectedRoute({ children, role }: Props) {
  const { user, loading } = useAuth();
  const router = useRouter();

  const allowed = !!user && (!role || user.role === role);

  useEffect(() => {
    if (loading) return;
    if (!user) router.replace("/login");
    else if (role && user.role !== role) router.replace(homeFor(user));
  }, [loading, user, role, router]);

  if (loading || !allowed) return <Spinner text="Checking your access..." />;
  return <>{children}</>;
}
