"use client";

// Top navigation. The links change depending on who is logged in.

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";

import { useAuth } from "@/lib/auth-context";

const customerLinks = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/services", label: "Services" },
  { href: "/bookings", label: "My Bookings" },
];

const adminLinks = [
  { href: "/admin", label: "Dashboard" },
  { href: "/admin/services", label: "Services" },
  { href: "/admin/bookings", label: "Bookings" },
  { href: "/admin/users", label: "Users" },
];

const guestLinks = [{ href: "/services", label: "Services" }];

export default function Navbar() {
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [menuOpen, setMenuOpen] = useState(false);

  const links = !user ? guestLinks : user.role === "ADMIN" ? adminLinks : customerLinks;

  const isActive = (href: string) =>
    href === "/admin" || href === "/dashboard" ? pathname === href : pathname.startsWith(href);

  const handleLogout = () => {
    logout();
    router.push("/login");
  };

  return (
    <header className="border-b border-slate-200 bg-white">
      <nav className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
        <Link href="/" className="text-lg font-semibold text-indigo-600">
          ServiceHub
        </Link>

        {/* Menu button, only on small screens */}
        <button className="rounded-md border border-slate-300 px-3 py-1 text-sm sm:hidden" onClick={() => setMenuOpen(!menuOpen)}>
          Menu
        </button>

        <div className={`${menuOpen ? "flex" : "hidden"} absolute left-0 right-0 top-14 z-10 flex-col gap-1 border-b border-slate-200 bg-white p-4 sm:static sm:flex sm:flex-row sm:items-center sm:gap-6 sm:border-0 sm:p-0`}>
          {links.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              onClick={() => setMenuOpen(false)}
              className={`text-sm ${isActive(link.href) ? "font-semibold text-indigo-600" : "text-slate-600 hover:text-slate-900"}`}
            >
              {link.label}
            </Link>
          ))}

          {user ? (
            <div className="flex items-center gap-3 sm:ml-4 sm:border-l sm:border-slate-200 sm:pl-4">
              <span className="text-sm text-slate-500">{user.full_name}</span>
              <button onClick={handleLogout} className="text-sm font-medium text-red-600 hover:text-red-700">
                Logout
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-4 sm:ml-4">
              <Link href="/login" className="text-sm text-slate-600 hover:text-slate-900">
                Login
              </Link>
              <Link href="/register" className="rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-700">
                Register
              </Link>
            </div>
          )}
        </div>
      </nav>
    </header>
  );
}
