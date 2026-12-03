"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import Button from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/FormFields";
import { ErrorMessage } from "@/components/ui/States";
import { authApi } from "@/lib/api";
import { homeFor, useAuth } from "@/lib/auth-context";

type Errors = Partial<Record<"fullName" | "email" | "password" | "confirm", string>>;

export default function RegisterPage() {
  const { user, login } = useAuth();
  const router = useRouter();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [errors, setErrors] = useState<Errors>({});
  const [serverError, setServerError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (user) router.replace(homeFor(user));
  }, [user, router]);

  // Same rules as the backend
  function validate(): Errors {
    const found: Errors = {};
    if (fullName.trim().length < 2) found.fullName = "Enter your full name";
    if (!/^\S+@\S+\.\S+$/.test(email)) found.email = "Enter a valid email";
    if (password.length < 8) found.password = "At least 8 characters";
    else if (!/[A-Za-z]/.test(password) || !/\d/.test(password)) found.password = "Use at least one letter and one number";
    if (confirm !== password) found.confirm = "Passwords do not match";
    return found;
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    const found = validate();
    setErrors(found);
    if (Object.keys(found).length) return;

    setSubmitting(true);
    setServerError(null);
    try {
      await authApi.register(fullName.trim(), email, password);
      // Log in straight away so the user doesn't have to type it again
      const loggedIn = await login(email, password);
      router.push(homeFor(loggedIn));
    } catch (err) {
      setServerError((err as Error).message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-md">
      <Card>
        <h1 className="text-xl font-semibold text-slate-900">Create an account</h1>
        <p className="mt-1 text-sm text-slate-500">Register to book services.</p>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4" noValidate>
          {serverError && <ErrorMessage message={serverError} />}
          <Input label="Full name" name="fullName" autoComplete="name" value={fullName} onChange={(e) => setFullName(e.target.value)} error={errors.fullName} />
          <Input label="Email" name="email" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} error={errors.email} />
          <Input label="Password" name="password" type="password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} error={errors.password} />
          <Input label="Confirm password" name="confirm" type="password" autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} error={errors.confirm} />
          <Button type="submit" loading={submitting} className="w-full">
            Create account
          </Button>
        </form>

        <p className="mt-4 text-center text-sm text-slate-500">
          Already registered?{" "}
          <Link href="/login" className="text-indigo-600 hover:underline">
            Log in
          </Link>
        </p>
      </Card>
    </div>
  );
}
