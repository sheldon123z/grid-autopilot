import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";
import type {
  ChatMessage,
  ChatSession,
  QuickChatState,
  SelectionContext,
} from "../types/chat";
import { chatApi } from "../services/chatApi";
import { executionApi } from "../services/executionApi";
import { ragflowApi, type Dataset, type Document, type HealthStatus } from "../services/ragflowApi";
import { OfflineQueue, type QueuedMessage } from "../utils/network/OfflineQueue";

// ============ Ollama Status Types ============

export type OllamaServiceStatus = "idle" | "checking" | "starting" | "pulling" | "ready" | "error";

export interface OllamaState {
  /** Current Ollama service status */
  status: OllamaServiceStatus;
  /** Human-readable message about current status */
  message: string | null;
  /** Model pull progress (0-100) when pulling */
  progress: number | null;
  /** Current model being used/pulled */
  currentModel: string | null;
  /** Whether auto-start is enabled */
  autoStart: boolean;
}

// ============ Knowledge Base Types ============

export type KnowledgeBaseStatus = "idle" | "loading" | "ready" | "error";

export interface KnowledgeBaseState {
  /** Current knowledge base service status */
  status: KnowledgeBaseStatus;
  /** RAGFlow health status */
  health: HealthStatus | null;
  /** List of available datasets */
  datasets: Dataset[];
  /** Currently selected dataset IDs for chat context */
  selectedDatasetIds: string[];
  /** Documents in the currently viewed dataset */
  currentDatasetDocuments: Document[];
  /** Currently viewing dataset ID */
  viewingDatasetId: string | null;
  /** Whether knowledge base panel is open */
  isPanelOpen: boolean;
  /** Loading state for datasets */
  isLoadingDatasets: boolean;
  /** Loading state for documents */
  isLoadingDocuments: boolean;
  /** Error message if any */
  errorMessage: string | null;
}

// ============ Offline Queue Types ============

export interface OfflineState {
  /** Whether currently offline */
  isOffline: boolean;
  /** Number of pending messages in queue */
  pendingCount: number;
  /** Whether currently processing queue */
  isProcessing: boolean;
  /** Last sync timestamp */
  lastSyncAt: number | null;
}

const DEFAULT_USER_ID = "default";

// ============ Offline Queue Instance ============

let offlineQueueInstance: OfflineQueue | null = null;

async function getOfflineQueue(): Promise<OfflineQueue> {
  if (!offlineQueueInstance) {
    offlineQueueInstance = new OfflineQueue({
      maxQueueSize: 100,
      defaultTtl: 24 * 60 * 60 * 1000, // 24 hours
      maxRetries: 5,
    });
    await offlineQueueInstance.init();
  }
  return offlineQueueInstance;
}

// ============ Pagination & Memory Configuration ============

/** Default page size for message loading */
const DEFAULT_PAGE_SIZE = 50;

/** Maximum messages to keep in memory per session */
const MAX_MESSAGES_IN_MEMORY = 500;

/** Threshold at which to start cleanup (percentage of max) */
const CLEANUP_THRESHOLD = 0.8;

/** Number of messages to remove during cleanup */
const CLEANUP_BATCH_SIZE = 100;

const createId = () => {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(16).slice(2)}`;
};

// ============ Pagination State ============

export interface MessagePaginationState {
  /** Current page number (1-indexed) */
  page: number;
  /** Total number of messages available */
  total: number;
  /** Whether more messages are available to load */
  hasMore: boolean;
  /** Whether currently loading more messages */
  isLoadingMore: boolean;
}

interface ChatState {
  sessions: ChatSession[];
  activeSessionId: string | null;
  messages: Record<string, ChatMessage[]>;
  /** Pagination state per session */
  pagination: Record<string, MessagePaginationState>;

  isSidebarOpen: boolean;
  isSessionListOpen: boolean;
  isLoading: boolean;

  selectionContext: SelectionContext | null;
  quickChat: QuickChatState;

  streamingMessageId: string | null;

  /** Ollama service state */
  ollama: OllamaState;

  createSession: (title?: string, context?: ChatSession["contextData"]) => Promise<string>;
  deleteSession: (sessionId: string) => Promise<void>;
  setActiveSession: (sessionId: string) => void;
  updateSessionTitle: (sessionId: string, title: string) => Promise<void>;
  loadSessions: () => Promise<void>;

  sendMessage: (content: string, sessionId?: string, context?: ChatSession["contextData"], fileIds?: string[]) => Promise<void>;
  loadMessages: (sessionId: string) => Promise<void>;
  /** Load more (older) messages for a session */
  loadMoreMessages: (sessionId: string) => Promise<void>;
  startBackgroundExecution: (content: string, sessionId?: string) => Promise<void>;

  toggleSidebar: () => void;
  openSidebar: () => void;
  closeSidebar: () => void;
  toggleSessionList: () => void;

  setSelectionContext: (context: SelectionContext | null) => void;
  openQuickChat: (position: { x: number; y: number }, prefillText?: string) => void;
  closeQuickChat: () => void;

  setStreamingMessage: (messageId: string | null) => void;
  appendToStreamingMessage: (content: string) => void;
  finalizeStreamingMessage: () => void;

  /** Cleanup old messages when memory threshold exceeded */
  cleanupOldMessages: (sessionId?: string) => void;
  /** Get pagination state for a session */
  getPagination: (sessionId: string) => MessagePaginationState | null;
  /** Check if session has more messages to load */
  hasMoreMessages: (sessionId: string) => boolean;

  /** Ollama management */
  checkOllamaStatus: () => Promise<void>;
  ensureOllamaReady: (model?: string) => Promise<boolean>;
  setOllamaAutoStart: (enabled: boolean) => void;

  /** Knowledge Base state */
  knowledgeBase: KnowledgeBaseState;

  /** Knowledge Base management */
  checkKnowledgeBaseHealth: () => Promise<void>;
  loadDatasets: () => Promise<void>;
  loadDatasetDocuments: (datasetId: string) => Promise<void>;
  selectDataset: (datasetId: string) => void;
  deselectDataset: (datasetId: string) => void;
  clearSelectedDatasets: () => void;
  setViewingDataset: (datasetId: string | null) => void;
  toggleKnowledgeBasePanel: () => void;
  openKnowledgeBasePanel: () => void;
  closeKnowledgeBasePanel: () => void;
  refreshDatasets: () => Promise<void>;
  deleteDataset: (datasetId: string) => Promise<void>;
  deleteDocument: (datasetId: string, documentId: string) => Promise<void>;

  /** Offline queue state */
  offline: OfflineState;

  /** Offline queue management */
  setOfflineStatus: (isOffline: boolean) => void;
  processOfflineQueue: () => Promise<void>;
  getQueuedMessages: () => Promise<QueuedMessage[]>;
  clearOfflineQueue: () => Promise<void>;
}

export const useChatStore = create<ChatState>()(
  persist(
    (set, get) => ({
      sessions: [],
      activeSessionId: null,
      messages: {},
      pagination: {},
      isSidebarOpen: false,
      isSessionListOpen: false,
      isLoading: false,
      selectionContext: null,
      quickChat: { isOpen: false, position: { x: 0, y: 0 } },
      streamingMessageId: null,
      ollama: {
        status: "idle",
        message: null,
        progress: null,
        currentModel: null,
        autoStart: true, // Auto-start Ollama by default
      },

      knowledgeBase: {
        status: "idle",
        health: null,
        datasets: [],
        selectedDatasetIds: [],
        currentDatasetDocuments: [],
        viewingDatasetId: null,
        isPanelOpen: false,
        isLoadingDatasets: false,
        isLoadingDocuments: false,
        errorMessage: null,
      },

      offline: {
        isOffline: typeof navigator !== "undefined" ? !navigator.onLine : false,
        pendingCount: 0,
        isProcessing: false,
        lastSyncAt: null,
      },

      createSession: async (title = "新对话", context = {}) => {
        const session = await chatApi.createSession({
          userId: DEFAULT_USER_ID,
          title,
          context,
        });

        set((state) => ({
          sessions: [session, ...state.sessions],
          activeSessionId: session.id,
          messages: { ...state.messages, [session.id]: [] },
        }));

        return session.id;
      },

      deleteSession: async (sessionId) => {
        await chatApi.deleteSession(sessionId);
        set((state) => {
          const nextSessions = state.sessions.filter((s) => s.id !== sessionId);
          const nextMessages = { ...state.messages };
          delete nextMessages[sessionId];
          return {
            sessions: nextSessions,
            messages: nextMessages,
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
        const response = await chatApi.listSessions(DEFAULT_USER_ID, 1, 50);
        set((state) => ({
          sessions: response.sessions,
          activeSessionId: state.activeSessionId || response.sessions[0]?.id || null,
        }));
      },

      sendMessage: async (content, sessionId, context, fileIds) => {
        const state = get();

        // Check offline status first
        if (state.offline.isOffline) {
          const targetSessionId = sessionId || state.activeSessionId || (await state.createSession());

          // Add optimistic user message
          const userMessage: ChatMessage = {
            id: createId(),
            sessionId: targetSessionId,
            role: "user",
            content,
            createdAt: new Date().toISOString(),
          };

          // Add pending indicator message
          const pendingMessage: ChatMessage = {
            id: createId(),
            sessionId: targetSessionId,
            role: "assistant",
            content: "📴 消息已保存到离线队列，将在网络恢复后自动发送",
            createdAt: new Date().toISOString(),
          };

          set((current) => ({
            messages: {
              ...current.messages,
              [targetSessionId]: [
                ...(current.messages[targetSessionId] || []),
                userMessage,
                pendingMessage,
              ],
            },
          }));

          // Queue the message for later
          try {
            const queue = await getOfflineQueue();
            await queue.enqueue({
              type: "chat_message",
              payload: {
                content,
                sessionId: targetSessionId,
                context,
                fileIds,
              },
            });

            // Update pending count
            const allQueued = await queue.getQueue();
            set((s) => ({
              offline: { ...s.offline, pendingCount: allQueued.length },
            }));
          } catch (error) {
            console.error("[OfflineQueue] Failed to queue message:", error);
          }
          return;
        }

        // Auto-start Ollama if enabled
        if (state.ollama.autoStart) {
          const isReady = await state.ensureOllamaReady();
          if (!isReady) {
            // If Ollama failed to start, show error in chat
            const errorMessage: ChatMessage = {
              id: createId(),
              sessionId: sessionId || state.activeSessionId || "",
              role: "assistant",
              content: `⚠️ ${state.ollama.message || "无法启动 AI 服务，请检查 Ollama 是否正确安装。"}`,
              createdAt: new Date().toISOString(),
            };
            const targetId = sessionId || state.activeSessionId;
            if (targetId) {
              set((current) => ({
                messages: {
                  ...current.messages,
                  [targetId]: [...(current.messages[targetId] || []), errorMessage],
                },
              }));
            }
            return;
          }
        }

        const targetSessionId = sessionId || state.activeSessionId || (await state.createSession());
        const userMessage: ChatMessage = {
          id: createId(),
          sessionId: targetSessionId,
          role: "user",
          content,
          createdAt: new Date().toISOString(),
        };

        const streamingMessageId = createId();
        const assistantMessage: ChatMessage = {
          id: streamingMessageId,
          sessionId: targetSessionId,
          role: "assistant",
          content: "",
          createdAt: new Date().toISOString(),
          streaming: true,
        };

        set((current) => ({
          messages: {
            ...current.messages,
            [targetSessionId]: [
              ...(current.messages[targetSessionId] || []),
              userMessage,
              assistantMessage,
            ],
          },
          streamingMessageId,
          isLoading: true,
        }));

        try {
          await chatApi.sendMessage(
            targetSessionId,
            content,
            (chunk) => get().appendToStreamingMessage(chunk),
            () => get().finalizeStreamingMessage(),
            () => get().finalizeStreamingMessage(),
            context,
            fileIds
          );
        } finally {
          set({ isLoading: false });
        }
      },

      loadMessages: async (sessionId) => {
        const response = await chatApi.getMessages(sessionId, DEFAULT_PAGE_SIZE);
        set((state) => ({
          messages: {
            ...state.messages,
            [sessionId]: response.messages,
          },
          pagination: {
            ...state.pagination,
            [sessionId]: {
              page: 1,
              total: response.total,
              hasMore: response.hasMore,
              isLoadingMore: false,
            },
          },
        }));
      },

      loadMoreMessages: async (sessionId) => {
        const state = get();
        const currentPagination = state.pagination[sessionId];

        // Don't load if already loading or no more messages
        if (!currentPagination || currentPagination.isLoadingMore || !currentPagination.hasMore) {
          return;
        }

        // Set loading state
        set((s) => ({
          pagination: {
            ...s.pagination,
            [sessionId]: {
              ...s.pagination[sessionId],
              isLoadingMore: true,
            },
          },
        }));

        try {
          const currentMessages = state.messages[sessionId] || [];
          const oldestMessageId = currentMessages[0]?.id;

          // Load older messages (before the oldest current message)
          const response = await chatApi.getMessages(sessionId, DEFAULT_PAGE_SIZE, oldestMessageId);

          set((s) => {
            const existingMessages = s.messages[sessionId] || [];
            // Prepend older messages, avoiding duplicates
            const existingIds = new Set(existingMessages.map((m) => m.id));
            const newMessages = response.messages.filter((m) => !existingIds.has(m.id));

            // Check if we should cleanup (memory management)
            const totalMessages = newMessages.length + existingMessages.length;
            let finalMessages = [...newMessages, ...existingMessages];

            if (totalMessages > MAX_MESSAGES_IN_MEMORY * CLEANUP_THRESHOLD) {
              // Remove oldest messages from the end (newest first, oldest last)
              const toRemove = Math.min(CLEANUP_BATCH_SIZE, finalMessages.length - DEFAULT_PAGE_SIZE);
              if (toRemove > 0) {
                finalMessages = finalMessages.slice(0, finalMessages.length - toRemove);
              }
            }

            return {
              messages: {
                ...s.messages,
                [sessionId]: finalMessages,
              },
              pagination: {
                ...s.pagination,
                [sessionId]: {
                  page: currentPagination.page + 1,
                  total: response.total,
                  hasMore: response.hasMore,
                  isLoadingMore: false,
                },
              },
            };
          });
        } catch (error) {
          // Reset loading state on error
          set((s) => ({
            pagination: {
              ...s.pagination,
              [sessionId]: {
                ...s.pagination[sessionId],
                isLoadingMore: false,
              },
            },
          }));
          throw error;
        }
      },

      startBackgroundExecution: async (content, sessionId) => {
        const state = get();
        const targetSessionId = sessionId || state.activeSessionId || (await state.createSession());
        const userMessage: ChatMessage = {
          id: createId(),
          sessionId: targetSessionId,
          role: "user",
          content,
          createdAt: new Date().toISOString(),
        };

        set((current) => ({
          messages: {
            ...current.messages,
            [targetSessionId]: [...(current.messages[targetSessionId] || []), userMessage],
          },
          isLoading: true,
        }));

        try {
          const summary = await executionApi.startBackgroundExecution({
            message: content,
            sessionId: targetSessionId,
            userId: DEFAULT_USER_ID,
          });

          const assistantMessage: ChatMessage = {
            id: createId(),
            sessionId: targetSessionId,
            role: "assistant",
            content: `任务已在后台执行。执行ID: ${summary.executionId}。请前往执行中心查看进度。`,
            createdAt: new Date().toISOString(),
          };

          set((current) => ({
            messages: {
              ...current.messages,
              [targetSessionId]: [...(current.messages[targetSessionId] || []), assistantMessage],
            },
          }));
        } catch (error) {
          const assistantMessage: ChatMessage = {
            id: createId(),
            sessionId: targetSessionId,
            role: "assistant",
            content: `后台执行启动失败: ${error instanceof Error ? error.message : "未知错误"}`,
            createdAt: new Date().toISOString(),
          };

          set((current) => ({
            messages: {
              ...current.messages,
              [targetSessionId]: [...(current.messages[targetSessionId] || []), assistantMessage],
            },
          }));
        } finally {
          set({ isLoading: false });
        }
      },

      toggleSidebar: () => set((state) => ({ isSidebarOpen: !state.isSidebarOpen })),
      openSidebar: () => set({ isSidebarOpen: true }),
      closeSidebar: () => set({ isSidebarOpen: false }),
      toggleSessionList: () => set((state) => ({ isSessionListOpen: !state.isSessionListOpen })),

      setSelectionContext: (context) => set({ selectionContext: context }),
      openQuickChat: (position, prefillText) =>
        set({ quickChat: { isOpen: true, position, prefillText } }),
      closeQuickChat: () => set({ quickChat: { isOpen: false, position: { x: 0, y: 0 } } }),

      setStreamingMessage: (messageId) => set({ streamingMessageId: messageId }),
      appendToStreamingMessage: (content) =>
        set((state) => {
          const messageId = state.streamingMessageId;
          if (!messageId) return state;

          const updatedMessages = { ...state.messages };
          Object.keys(updatedMessages).forEach((sessionId) => {
            updatedMessages[sessionId] = updatedMessages[sessionId].map((message) =>
              message.id === messageId
                ? { ...message, content: `${message.content}${content}` }
                : message
            );
          });

          return { messages: updatedMessages };
        }),
      finalizeStreamingMessage: () =>
        set((state) => {
          const messageId = state.streamingMessageId;
          if (!messageId) return state;

          const updatedMessages = { ...state.messages };
          Object.keys(updatedMessages).forEach((sessionId) => {
            updatedMessages[sessionId] = updatedMessages[sessionId].map((message) =>
              message.id === messageId ? { ...message, streaming: false } : message
            );
          });

          return { messages: updatedMessages, streamingMessageId: null };
        }),

      // ============ Memory Management ============

      cleanupOldMessages: (sessionId?: string) => {
        set((state) => {
          const updatedMessages = { ...state.messages };
          const sessionsToClean = sessionId ? [sessionId] : Object.keys(updatedMessages);

          sessionsToClean.forEach((sid) => {
            const messages = updatedMessages[sid];
            if (!messages || messages.length <= MAX_MESSAGES_IN_MEMORY * CLEANUP_THRESHOLD) {
              return;
            }

            // Keep the most recent messages, remove older ones
            const toKeep = MAX_MESSAGES_IN_MEMORY - CLEANUP_BATCH_SIZE;
            updatedMessages[sid] = messages.slice(-toKeep);

            // Update pagination to reflect that we have more messages available
            const currentPagination = state.pagination[sid];
            if (currentPagination) {
              state.pagination[sid] = {
                ...currentPagination,
                hasMore: true, // Since we removed messages, there are more to load
              };
            }
          });

          return { messages: updatedMessages };
        });
      },

      getPagination: (sessionId: string) => {
        return get().pagination[sessionId] || null;
      },

      hasMoreMessages: (sessionId: string) => {
        const pagination = get().pagination[sessionId];
        return pagination?.hasMore ?? false;
      },

      // ============ Ollama Management ============

      checkOllamaStatus: async () => {
        set((state) => ({
          ollama: { ...state.ollama, status: "checking" },
        }));

        try {
          const status = await chatApi.getOllamaStatus();
          const ollamaStatus: OllamaServiceStatus =
            status.service_status === "running" && status.model_status === "ready"
              ? "ready"
              : status.service_status === "starting"
                ? "starting"
                : status.model_status === "pulling"
                  ? "pulling"
                  : "idle";

          set((state) => ({
            ollama: {
              ...state.ollama,
              status: ollamaStatus,
              message: status.message,
              progress: status.progress ? status.progress * 100 : null,
              currentModel: status.current_model,
            },
          }));
        } catch (error) {
          set((state) => ({
            ollama: {
              ...state.ollama,
              status: "error",
              message: error instanceof Error ? error.message : "检查 Ollama 状态失败",
            },
          }));
        }
      },

      ensureOllamaReady: async (model?: string) => {
        const state = get();

        // If already ready, return immediately
        if (state.ollama.status === "ready") {
          return true;
        }

        set((s) => ({
          ollama: {
            ...s.ollama,
            status: "starting",
            message: "正在启动 AI 服务...",
          },
        }));

        try {
          const status = await chatApi.ensureOllamaReady(model);

          if (status.service_status === "running" && status.model_status === "ready") {
            set((s) => ({
              ollama: {
                ...s.ollama,
                status: "ready",
                message: "AI 服务已就绪",
                progress: null,
                currentModel: status.current_model,
              },
            }));
            return true;
          }

          // Handle pulling state
          if (status.model_status === "pulling") {
            set((s) => ({
              ollama: {
                ...s.ollama,
                status: "pulling",
                message: `正在下载模型 ${status.current_model}...`,
                progress: status.progress ? status.progress * 100 : 0,
                currentModel: status.current_model,
              },
            }));
            // Wait and retry
            await new Promise((resolve) => setTimeout(resolve, 2000));
            return await get().ensureOllamaReady(model);
          }

          // Handle error states
          set((s) => ({
            ollama: {
              ...s.ollama,
              status: "error",
              message: status.message || "AI 服务启动失败",
            },
          }));
          return false;
        } catch (error) {
          set((s) => ({
            ollama: {
              ...s.ollama,
              status: "error",
              message: error instanceof Error ? error.message : "AI 服务启动失败",
            },
          }));
          return false;
        }
      },

      setOllamaAutoStart: (enabled: boolean) => {
        set((state) => ({
          ollama: { ...state.ollama, autoStart: enabled },
        }));
      },

      // ============ Knowledge Base Management ============

      checkKnowledgeBaseHealth: async () => {
        set((state) => ({
          knowledgeBase: {
            ...state.knowledgeBase,
            status: "loading",
            errorMessage: null,
          },
        }));

        try {
          const health = await ragflowApi.getHealth();
          set((state) => ({
            knowledgeBase: {
              ...state.knowledgeBase,
              status: health.status === "healthy" ? "ready" : "error",
              health,
              errorMessage: health.status !== "healthy" ? health.message : null,
            },
          }));
        } catch (error) {
          set((state) => ({
            knowledgeBase: {
              ...state.knowledgeBase,
              status: "error",
              errorMessage: error instanceof Error ? error.message : "知识库服务连接失败",
            },
          }));
        }
      },

      loadDatasets: async () => {
        const state = get();
        if (state.knowledgeBase.isLoadingDatasets) return;

        set((s) => ({
          knowledgeBase: {
            ...s.knowledgeBase,
            isLoadingDatasets: true,
            errorMessage: null,
          },
        }));

        try {
          const datasets = await ragflowApi.listDatasets();
          set((s) => ({
            knowledgeBase: {
              ...s.knowledgeBase,
              datasets,
              isLoadingDatasets: false,
              status: "ready",
            },
          }));
        } catch (error) {
          set((s) => ({
            knowledgeBase: {
              ...s.knowledgeBase,
              isLoadingDatasets: false,
              errorMessage: error instanceof Error ? error.message : "加载知识库列表失败",
            },
          }));
        }
      },

      loadDatasetDocuments: async (datasetId: string) => {
        set((state) => ({
          knowledgeBase: {
            ...state.knowledgeBase,
            isLoadingDocuments: true,
            viewingDatasetId: datasetId,
            errorMessage: null,
          },
        }));

        try {
          const documents = await ragflowApi.listDocuments(datasetId);
          set((state) => ({
            knowledgeBase: {
              ...state.knowledgeBase,
              currentDatasetDocuments: documents,
              isLoadingDocuments: false,
            },
          }));
        } catch (error) {
          set((state) => ({
            knowledgeBase: {
              ...state.knowledgeBase,
              isLoadingDocuments: false,
              errorMessage: error instanceof Error ? error.message : "加载文档列表失败",
            },
          }));
        }
      },

      selectDataset: (datasetId: string) => {
        set((state) => {
          const currentIds = state.knowledgeBase.selectedDatasetIds;
          if (currentIds.includes(datasetId)) return state;
          return {
            knowledgeBase: {
              ...state.knowledgeBase,
              selectedDatasetIds: [...currentIds, datasetId],
            },
          };
        });
      },

      deselectDataset: (datasetId: string) => {
        set((state) => ({
          knowledgeBase: {
            ...state.knowledgeBase,
            selectedDatasetIds: state.knowledgeBase.selectedDatasetIds.filter(
              (id) => id !== datasetId
            ),
          },
        }));
      },

      clearSelectedDatasets: () => {
        set((state) => ({
          knowledgeBase: {
            ...state.knowledgeBase,
            selectedDatasetIds: [],
          },
        }));
      },

      setViewingDataset: (datasetId: string | null) => {
        set((state) => ({
          knowledgeBase: {
            ...state.knowledgeBase,
            viewingDatasetId: datasetId,
            currentDatasetDocuments: datasetId === null ? [] : state.knowledgeBase.currentDatasetDocuments,
          },
        }));
      },

      toggleKnowledgeBasePanel: () => {
        set((state) => ({
          knowledgeBase: {
            ...state.knowledgeBase,
            isPanelOpen: !state.knowledgeBase.isPanelOpen,
          },
        }));
      },

      openKnowledgeBasePanel: () => {
        set((state) => ({
          knowledgeBase: {
            ...state.knowledgeBase,
            isPanelOpen: true,
          },
        }));
      },

      closeKnowledgeBasePanel: () => {
        set((state) => ({
          knowledgeBase: {
            ...state.knowledgeBase,
            isPanelOpen: false,
          },
        }));
      },

      refreshDatasets: async () => {
        await get().loadDatasets();
      },

      deleteDataset: async (datasetId: string) => {
        try {
          await ragflowApi.deleteDataset(datasetId);
          set((state) => ({
            knowledgeBase: {
              ...state.knowledgeBase,
              datasets: state.knowledgeBase.datasets.filter((d) => d.id !== datasetId),
              selectedDatasetIds: state.knowledgeBase.selectedDatasetIds.filter(
                (id) => id !== datasetId
              ),
              viewingDatasetId:
                state.knowledgeBase.viewingDatasetId === datasetId
                  ? null
                  : state.knowledgeBase.viewingDatasetId,
            },
          }));
        } catch (error) {
          set((state) => ({
            knowledgeBase: {
              ...state.knowledgeBase,
              errorMessage: error instanceof Error ? error.message : "删除知识库失败",
            },
          }));
          throw error;
        }
      },

      deleteDocument: async (datasetId: string, documentId: string) => {
        try {
          await ragflowApi.deleteDocument(datasetId, documentId);
          set((state) => ({
            knowledgeBase: {
              ...state.knowledgeBase,
              currentDatasetDocuments: state.knowledgeBase.currentDatasetDocuments.filter(
                (d) => d.id !== documentId
              ),
            },
          }));
        } catch (error) {
          set((state) => ({
            knowledgeBase: {
              ...state.knowledgeBase,
              errorMessage: error instanceof Error ? error.message : "删除文档失败",
            },
          }));
          throw error;
        }
      },

      // ============ Offline Queue Management ============

      setOfflineStatus: (isOffline: boolean) => {
        set((state) => ({
          offline: { ...state.offline, isOffline },
        }));

        // When coming back online, process queue
        if (!isOffline) {
          get().processOfflineQueue();
        }
      },

      processOfflineQueue: async () => {
        const state = get();
        if (state.offline.isProcessing || state.offline.isOffline) {
          return;
        }

        set((s) => ({
          offline: { ...s.offline, isProcessing: true },
        }));

        try {
          const queue = await getOfflineQueue();
          const pendingMessages = await queue.getQueue();

          for (const queuedMsg of pendingMessages) {
            try {
              // Reconstruct the message and send it
              const payload = queuedMsg.payload as {
                content: string;
                sessionId: string;
                context?: ChatSession["contextData"];
                fileIds?: string[];
              };

              // Send without offline queue (to avoid loop)
              await chatApi.sendMessage(
                payload.sessionId,
                payload.content,
                (chunk) => get().appendToStreamingMessage(chunk),
                () => get().finalizeStreamingMessage(),
                () => get().finalizeStreamingMessage(),
                payload.context,
                payload.fileIds
              );

              // Remove from queue on success
              await queue.remove(queuedMsg.id);

              // Update pending count
              const remaining = await queue.getQueue();
              set((s) => ({
                offline: { ...s.offline, pendingCount: remaining.length },
              }));
            } catch (error) {
              // Mark as failed, will be retried later
              await queue.markFailed(queuedMsg.id, error instanceof Error ? error.message : "发送失败");
            }
          }

          set((s) => ({
            offline: {
              ...s.offline,
              isProcessing: false,
              lastSyncAt: Date.now(),
            },
          }));
        } catch (error) {
          console.error("[OfflineQueue] Processing failed:", error);
          set((s) => ({
            offline: { ...s.offline, isProcessing: false },
          }));
        }
      },

      getQueuedMessages: async () => {
        const queue = await getOfflineQueue();
        return queue.getQueue();
      },

      clearOfflineQueue: async () => {
        const queue = await getOfflineQueue();
        await queue.clear();
        set((state) => ({
          offline: { ...state.offline, pendingCount: 0 },
        }));
      },
    }),
    {
      name: "grid-chat-storage",
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        activeSessionId: state.activeSessionId,
        isSidebarOpen: state.isSidebarOpen,
        // Persist knowledge base selections
        knowledgeBase: {
          selectedDatasetIds: state.knowledgeBase.selectedDatasetIds,
          isPanelOpen: state.knowledgeBase.isPanelOpen,
        },
      }),
    }
  )
);
