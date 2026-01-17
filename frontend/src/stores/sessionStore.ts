import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";
import type { ChatSession } from "../../types/chat";
import { chatApi } from "../../services/chatApi";

const DEFAULT_USER_ID = "default";

interface SessionState {
  sessions: ChatSession[];
  activeSessionId: string | null;
  isLoading: boolean;

  createSession: (title?: string, context?: ChatSession["contextData"]) => Promise<string>;
  deleteSession: (sessionId: string) => Promise<void>;
  setActiveSession: (sessionId: string) => void;
  updateSessionTitle: (sessionId: string, title: string) => Promise<void>;
  loadSessions: () => Promise<void>;
}

export const useSessionStore = create<SessionState>()(
  persist(
    (set, get) => ({
      sessions: [],
      activeSessionId: null,
      isLoading: false,

      createSession: async (title = "新对话", context = {}) => {
        const session = await chatApi.createSession({
          userId: DEFAULT_USER_ID,
          title,
          context,
        });

        set((state) => ({
          sessions: [session, ...state.sessions],
          activeSessionId: session.id,
        }));

        return session.id;
      },

      deleteSession: async (sessionId) => {
        await chatApi.deleteSession(sessionId);
        set((state) => {
          const nextSessions = state.sessions.filter((s) => s.id !== sessionId);
          return {
            sessions: nextSessions,
            activeSessionId:
              state.activeSessionId === sessionId
                ? nextSessions[0]?.id || null
                : state.activeSessionId,
          };
        });
      },

      setActiveSession: (sessionId) => set({ activeSessionId: sessionId }),

      updateSessionTitle: async (sessionId, title) => {
        const updated = await chatApi.updateSession(sessionId, { title });
        set((state) => ({
          sessions: state.sessions.map((session) =>
            session.id === sessionId ? { ...session, title: updated.title } : session
          ),
        }));
      },

      loadSessions: async () => {
        set({ isLoading: true });
        try {
          const response = await chatApi.listSessions(DEFAULT_USER_ID, 1, 50);
          set((state) => ({
            sessions: response.sessions,
            activeSessionId: state.activeSessionId || response.sessions[0]?.id || null,
            isLoading: false,
          }));
        } catch (error) {
          set({ isLoading: false });
          throw error;
        }
      },
    }),
    {
      name: "grid-chat-sessions",
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        activeSessionId: state.activeSessionId,
      }),
    }
  )
);