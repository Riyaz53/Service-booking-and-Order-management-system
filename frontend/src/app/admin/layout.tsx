import ProtectedRoute from "@/components/ProtectedRoute";

// Every page under /admin is wrapped here, so no admin page can forget the check.
export default function AdminLayout({ children }: LayoutProps<"/admin">) {
  return <ProtectedRoute role="ADMIN">{children}</ProtectedRoute>;
}
