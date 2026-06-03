"use client";

import { useState } from "react";
import { createUser, listUsers } from "@/lib/api";
import type { UserProfile } from "@/lib/types";

interface Props {
  defaultOrgId: string;
  onCreated: (users: UserProfile[]) => void;
}

const ROLES = ["VIEWER", "EDITOR", "HOD", "ADMIN", "QUALITY", "AUDITOR"];

export function AddUserForm({ defaultOrgId, onCreated }: Props) {
  const [open, setOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState({
    id: "",
    org_id: defaultOrgId,
    name: "",
    role: "VIEWER",
    department: "",
    ceiling_level: 10,
    compliance_clearance: "",
  });

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await createUser({
        id: form.id.trim(),
        org_id: form.org_id.trim(),
        name: form.name.trim(),
        role: form.role,
        department: form.department.trim(),
        ceiling_level: form.ceiling_level,
        write_ceiling: null,
        compliance_clearance: form.compliance_clearance
          .split(",")
          .map((t) => t.trim())
          .filter(Boolean),
        status: "ACTIVE",
      });
      const users = await listUsers(form.org_id.trim());
      onCreated(users);
      setOpen(false);
      setForm((f) => ({ ...f, id: "", name: "", department: "", compliance_clearance: "" }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create user");
    } finally {
      setSaving(false);
    }
  }

  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
      >
        + Add user (database)
      </button>
    );
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="w-full rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-3 text-sm"
    >
      <h3 className="font-semibold text-slate-800">New user profile</h3>
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="flex flex-col gap-1">
          User ID
          <input
            required
            className="rounded border px-2 py-1"
            value={form.id}
            onChange={(e) => setForm({ ...form, id: e.target.value })}
            placeholder="U-PHARM-01"
          />
        </label>
        <label className="flex flex-col gap-1">
          Name
          <input
            required
            className="rounded border px-2 py-1"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
          />
        </label>
        <label className="flex flex-col gap-1">
          Role
          <select
            className="rounded border px-2 py-1"
            value={form.role}
            onChange={(e) => setForm({ ...form, role: e.target.value })}
          >
            {ROLES.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1">
          Department
          <input
            required
            className="rounded border px-2 py-1"
            value={form.department}
            onChange={(e) => setForm({ ...form, department: e.target.value })}
            placeholder="pharmacy"
          />
        </label>
        <label className="flex flex-col gap-1">
          Ceiling level (1–15)
          <input
            type="number"
            min={1}
            max={15}
            required
            className="rounded border px-2 py-1"
            value={form.ceiling_level}
            onChange={(e) =>
              setForm({ ...form, ceiling_level: Number(e.target.value) })
            }
          />
        </label>
        <label className="flex flex-col gap-1">
          Compliance (comma-separated)
          <input
            className="rounded border px-2 py-1"
            value={form.compliance_clearance}
            onChange={(e) =>
              setForm({ ...form, compliance_clearance: e.target.value })
            }
            placeholder="MNPI, CONFIDENTIAL"
          />
        </label>
      </div>
      {error && <p className="text-red-600 text-xs">{error}</p>}
      <div className="flex gap-2">
        <button
          type="submit"
          disabled={saving}
          className="rounded-lg bg-emerald-600 px-4 py-2 text-white font-medium disabled:opacity-50"
        >
          {saving ? "Saving…" : "Save to Supabase"}
        </button>
        <button
          type="button"
          onClick={() => setOpen(false)}
          className="rounded-lg border px-4 py-2"
        >
          Cancel
        </button>
      </div>
    </form>
  );
}
