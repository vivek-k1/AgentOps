"use client";

import { FormEvent, useEffect, useState } from "react";
import { api } from "@/lib/api";

type Item = {
  id: "openai" | "anthropic" | "openrouter";
  label: string;
  configured: boolean;
  source: string | null;
  hint: string | null;
};

const FIELDS: { id: Item["id"]; key: string; placeholder: string }[] = [
  { id: "openai", key: "openai_api_key", placeholder: "sk-..." },
  { id: "anthropic", key: "anthropic_api_key", placeholder: "sk-ant-..." },
  { id: "openrouter", key: "openrouter_api_key", placeholder: "sk-or-..." },
];

export function ProviderKeys({ variant = "panel" }: { variant?: "sidebar" | "panel" }) {
  const [open, setOpen] = useState(variant === "panel");
  const [items, setItems] = useState<Item[]>([]);
  const [values, setValues] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  async function refresh() {
    const data = await api<{ items: Item[] }>("/api/v1/provider-credentials");
    setItems(data.items);
  }

  useEffect(() => {
    refresh().catch(() => undefined);
  }, []);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSaved(false);
    const body: Record<string, string> = {};
    for (const field of FIELDS) {
      const value = values[field.id]?.trim();
      if (value) body[field.key] = value;
    }
    if (Object.keys(body).length === 0) {
      setError("Paste a key to save.");
      return;
    }
    try {
      await api("/api/v1/auth/csrf");
      const data = await api<{ items: Item[] }>("/api/v1/provider-credentials", {
        method: "PUT",
        body: JSON.stringify(body),
      });
      setItems(data.items);
      setValues({});
      setSaved(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save keys");
    }
  }

  async function clearKey(id: Item["id"]) {
    const field = FIELDS.find((f) => f.id === id);
    if (!field) return;
    setError(null);
    try {
      await api("/api/v1/auth/csrf");
      const data = await api<{ items: Item[] }>("/api/v1/provider-credentials", {
        method: "PUT",
        body: JSON.stringify({ [field.key]: "" }),
      });
      setItems(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not clear key");
    }
  }

  const configured = items.filter((i) => i.configured).length;

  return (
    <div className={variant === "sidebar" ? "shrink-0 border-t px-2 py-2" : "p-3"}>
      <button
        type="button"
        className="flex w-full items-center justify-between text-left text-[12px] text-[var(--text-secondary)]"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
      >
        <span>Model keys</span>
        <span className="mono text-[11px] text-[var(--text-muted)]">{configured}/3</span>
      </button>
      {open && (
        <form className="mt-2 space-y-2" onSubmit={onSubmit}>
          <p className="text-[11px] leading-4 text-[var(--text-muted)]">
            Stored encrypted on the server. The full key is never shown again.
          </p>
          {FIELDS.map((field) => {
            const item = items.find((i) => i.id === field.id);
            return (
              <label key={field.id} className="block">
                <span className="mb-1 flex items-center justify-between text-[11px] text-[var(--text-muted)]">
                  <span>{item?.label || field.id}</span>
                  <span className="mono">
                    {item?.configured ? `····${item.hint === "env" ? "env" : item.hint}` : "unset"}
                  </span>
                </span>
                <input
                  type="password"
                  autoComplete="off"
                  className="input h-7 font-mono text-[11px]"
                  placeholder={field.placeholder}
                  value={values[field.id] || ""}
                  onChange={(e) => setValues((s) => ({ ...s, [field.id]: e.target.value }))}
                />
                {item?.source === "stored" && (
                  <button
                    type="button"
                    className="mt-1 text-[11px] text-[var(--text-muted)] hover:text-[var(--text-primary)]"
                    onClick={() => clearKey(field.id)}
                  >
                    Clear stored key
                  </button>
                )}
              </label>
            );
          })}
          {error && <p className="text-[11px] text-[var(--error)]">{error}</p>}
          {saved && <p className="text-[11px] text-[var(--success)]">Keys saved on the server.</p>}
          <button className="btn btn-primary btn-sm w-full">Save keys</button>
        </form>
      )}
    </div>
  );
}
