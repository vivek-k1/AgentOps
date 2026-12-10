"use client";

import { useAppStore } from "./store";

export function useWorkspaceId() {
  return useAppStore((s) => s.workspaceId);
}
