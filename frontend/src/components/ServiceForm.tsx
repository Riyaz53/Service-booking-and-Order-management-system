"use client";

// Create / edit form for a service (admin). Checks the input before sending,
// and shows the backend's error message if it still fails (e.g. duplicate name).

import { useState } from "react";

import Button from "@/components/ui/Button";
import { Input, Textarea } from "@/components/ui/FormFields";
import { ErrorMessage } from "@/components/ui/States";
import type { ServiceInput } from "@/lib/api";
import type { Service } from "@/types";

type Props = {
  initial?: Service; // when editing
  onSubmit: (data: ServiceInput) => Promise<void>;
  onCancel: () => void;
};

type Errors = Partial<Record<"name" | "price" | "duration_minutes", string>>;

export default function ServiceForm({ initial, onSubmit, onCancel }: Props) {
  const [name, setName] = useState(initial?.name ?? "");
  const [description, setDescription] = useState(initial?.description ?? "");
  const [price, setPrice] = useState(initial?.price ?? "");
  const [duration, setDuration] = useState(String(initial?.duration_minutes ?? 60));
  const [errors, setErrors] = useState<Errors>({});
  const [serverError, setServerError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  // Same rules as the backend, checked here first for quick feedback
  function validate(): Errors {
    const found: Errors = {};
    if (name.trim().length < 2) found.name = "Name must have at least 2 characters";
    const priceNumber = Number(price);
    if (price === "" || Number.isNaN(priceNumber) || priceNumber < 0) found.price = "Enter a price of 0 or more";
    else if (!/^\d+(\.\d{1,2})?$/.test(String(price))) found.price = "Use at most 2 decimal places";
    const minutes = Number(duration);
    if (!Number.isInteger(minutes) || minutes <= 0 || minutes > 480) found.duration_minutes = "Duration must be 1 to 480 minutes";
    return found;
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    const found = validate();
    setErrors(found);
    if (Object.keys(found).length > 0) return;

    setSaving(true);
    setServerError(null);
    try {
      await onSubmit({
        name: name.trim(),
        description: description.trim() || null,
        price: String(price),
        duration_minutes: Number(duration),
      });
    } catch (err) {
      setServerError((err as Error).message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4" noValidate>
      {serverError && <ErrorMessage message={serverError} />}
      <Input label="Name" name="name" value={name} onChange={(e) => setName(e.target.value)} error={errors.name} />
      <Textarea label="Description" name="description" value={description} onChange={(e) => setDescription(e.target.value)} />
      <div className="grid gap-4 sm:grid-cols-2">
        <Input label="Price (Rs.)" name="price" type="number" step="0.01" min="0" value={price} onChange={(e) => setPrice(e.target.value)} error={errors.price} />
        <Input label="Duration (minutes)" name="duration" type="number" min="1" max="480" value={duration} onChange={(e) => setDuration(e.target.value)} error={errors.duration_minutes} />
      </div>
      <div className="flex gap-3">
        <Button type="submit" loading={saving}>
          {initial ? "Save changes" : "Create service"}
        </Button>
        <Button type="button" variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
      </div>
    </form>
  );
}
