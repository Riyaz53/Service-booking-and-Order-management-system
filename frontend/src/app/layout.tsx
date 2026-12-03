import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import { Suspense } from "react";

import Navbar from "@/components/Navbar";
import { AuthProvider } from "@/lib/auth-context";

import "./globals.css";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "ServiceHub - Book home services",
  description: "Browse services, book a time and manage your bookings.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col font-sans">
        {/* AuthProvider makes the logged-in user available to every page */}
        <AuthProvider>
          {/* Navbar reads the current URL, so it needs a Suspense boundary in this Next.js version */}
          <Suspense fallback={<div className="h-14 border-b border-slate-200 bg-white" />}>
            <Navbar />
          </Suspense>
          <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8">{children}</main>
          <footer className="border-t border-slate-200 py-4 text-center text-xs text-slate-400">
            ServiceHub · All times are Nepal time (UTC+5:45)
          </footer>
        </AuthProvider>
      </body>
    </html>
  );
}
