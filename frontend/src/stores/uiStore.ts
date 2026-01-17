import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";
import type { QuickChatState, SelectionContext } from "../../types/chat";

interface UIState {
  isSidebarOpen: boolean;
  isSessionListOpen: boolean;
  selectionContext: SelectionContext | null;
  quickChat: QuickChatState;

  toggleSidebar: () => void;
  openSidebar: () => void;
  closeSidebar: () => void;

  toggleSessionList: () => void;
  openSessionList: () => void;
  closeSessionList: () => void;

  setSelectionContext: (context: SelectionContext | null) => void;
  openQuickChat: (position: { x: number; y: number }, prefillText?: string) => void;
  closeQuickChat: () => void;
}

export const useUIStore = create<UIState>()(
  persist(
    (set) => ({
      isSidebarOpen: false,
      isSessionListOpen: false,
      selectionContext: null,
      quickChat: { isOpen: false, position: { x: 0, y: 0 } },

      toggleSidebar: () => set((state) => ({ isSidebarOpen: !state.isSidebarOpen })),
      openSidebar: () => set({ isSidebarOpen: true }),
      closeSidebar: () => set({ isSidebarOpen: false }),

      toggleSessionList: () => set((state) => ({ isSessionListOpen: !state.isSessionListOpen })),
      openSessionList: () => set({ isSessionListOpen: true }),
      closeSessionList: () => set({ isSessionListOpen: false }),

      setSelectionContext: (context) => set({ selectionContext: context }),
      openQuickChat: (position, prefillText) =>
        set({ quickChat: { isOpen: true, position, prefillText } }),
      closeQuickChat: () =>
        set({ quickChat: { isOpen: false, position: { x: 0, y: 0 } } }),
    }),
    {
      name: "grid-chat-ui",
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        isSidebarOpen: state.isSidebarOpen,
        isSessionListOpen: state.isSessionListOpen,
      }),
    }
  )
);