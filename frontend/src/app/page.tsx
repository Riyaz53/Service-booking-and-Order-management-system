"use client";

// Home page: short intro. Logged-in users get a link to their own dashboard.

import Link from "next/link";

import { homeFor, useAuth } from "@/lib/auth-context";

export default function HomePage() {
  const { user } = useAuth();

  return (
    <section className="py-12 text-center sm:py-20">
      <h1 className="text-3xl font-bold text-slate-900 sm:text-5xl">Home services, booked in minutes</h1>
      <p className="mx-auto mt-4 max-w-xl text-slate-600">
        Find cleaning, repairs and more. Pick a time that suits you and track your booking until the job is done.
      </p>
      <div className="mt-8 flex flex-wrap justify-center gap-3">
        <Link href="/services" className="rounded-md bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-indigo-700">
          Browse services
        </Link>
        {user ? (
          <Link href={homeFor(user)} className="rounded-md border border-slate-300 bg-white px-5 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50">
            Go to my dashboard
          </Link>
        ) : (
          <Link href="/register" className="rounded-md border border-slate-300 bg-white px-5 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50">
            Create an account
          </Link>
        )}
      </div>
    </section>
  );
}
