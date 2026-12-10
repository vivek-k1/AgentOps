import { create } from "zustand";

type Me = {
  id: string;
  email: string;
  display_name: string;
  workspaces: { id: string; name: string; role: string; is_demo: boolean }[];
};

type AppState = {
  me: Me | null;
  workspaceId: string | null;
  setMe: (me: Me | null) => void;
  setWorkspaceId: (id: string) => void;
};

export const useAppStore = create<AppState>((set) => ({
  me: null,
  workspaceId: null,
  setMe: (me) => set({ me, workspaceId: me?.workspaces[0]?.id ?? null }),
  setWorkspaceId: (id) => set({ workspaceId: id }),
}));
