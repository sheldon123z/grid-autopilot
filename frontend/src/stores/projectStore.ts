/**
 * Project Store
 *
 * Zustand store for managing project workspace state.
 */

import { create } from "zustand";
import { devtools, persist } from "zustand/middleware";

// ============================================
// Types
// ============================================

export type ContentStrategy = "full_text" | "summary" | "rag" | "auto";
export type ProcessingStatus = "pending" | "processing" | "completed" | "failed";
export type MemoryType = "fact" | "preference" | "instruction" | "context" | "entity";

export interface ProjectSettings {
  context_strategy: ContentStrategy;
  auto_summary: boolean;
  rag_enabled: boolean;
  max_context_tokens: number;
  embedding_model: string;
}

export interface Project {
  id: string;
  user_id: string;
  name: string;
  description?: string;
  icon: string;
  settings: ProjectSettings;
  created_at: string;
  updated_at: string;
  archived_at?: string;
}

export interface ProjectSummary {
  id: string;
  name: string;
  description?: string;
  icon: string;
  session_count: number;
  document_count: number;
  memory_count: number;
  created_at: string;
  updated_at: string;
  archived_at?: string;
}

export interface ProjectDocument {
  id: string;
  project_id: string;
  filename: string;
  file_type: string;
  file_size: number;
  storage_path: string;
  processing_status: ProcessingStatus;
  content_strategy: ContentStrategy;
  summary?: string;
  chunk_count: number;
  error_message?: string;
  created_at: string;
  updated_at: string;
}

export interface ProjectMemory {
  id: string;
  project_id: string;
  memory_type: MemoryType;
  content: string;
  source_message_id?: string;
  confidence: number;
  created_at: string;
  expires_at?: string;
}

export interface ProjectSession {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

// ============================================
// Store State
// ============================================

interface ProjectState {
  // Data
  projects: ProjectSummary[];
  currentProject: Project | null;
  currentProjectDocuments: ProjectDocument[];
  currentProjectMemories: ProjectMemory[];
  currentProjectSessions: ProjectSession[];

  // UI State
  isLoading: boolean;
  isSidebarOpen: boolean;
  selectedDocumentId: string | null;
  uploadProgress: number;
  error: string | null;

  // Actions
  setProjects: (projects: ProjectSummary[]) => void;
  setCurrentProject: (project: Project | null) => void;
  addProject: (project: ProjectSummary) => void;
  updateProject: (id: string, updates: Partial<ProjectSummary>) => void;
  removeProject: (id: string) => void;

  setDocuments: (documents: ProjectDocument[]) => void;
  addDocument: (document: ProjectDocument) => void;
  updateDocument: (id: string, updates: Partial<ProjectDocument>) => void;
  removeDocument: (id: string) => void;

  setMemories: (memories: ProjectMemory[]) => void;
  addMemory: (memory: ProjectMemory) => void;
  removeMemory: (id: string) => void;

  setSessions: (sessions: ProjectSession[]) => void;

  setLoading: (loading: boolean) => void;
  setSidebarOpen: (open: boolean) => void;
  setSelectedDocument: (id: string | null) => void;
  setUploadProgress: (progress: number) => void;
  setError: (error: string | null) => void;
  clearCurrentProject: () => void;
}

// ============================================
// Store Implementation
// ============================================

export const useProjectStore = create<ProjectState>()(
  devtools(
    persist(
      (set) => ({
        // Initial state
        projects: [],
        currentProject: null,
        currentProjectDocuments: [],
        currentProjectMemories: [],
        currentProjectSessions: [],
        isLoading: false,
        isSidebarOpen: true,
        selectedDocumentId: null,
        uploadProgress: 0,
        error: null,

        // Project actions
        setProjects: (projects) => set({ projects }),

        setCurrentProject: (project) =>
          set({
            currentProject: project,
            currentProjectDocuments: [],
            currentProjectMemories: [],
            currentProjectSessions: [],
            selectedDocumentId: null,
          }),

        addProject: (project) =>
          set((state) => ({
            projects: [project, ...state.projects],
          })),

        updateProject: (id, updates) =>
          set((state) => ({
            projects: state.projects.map((p) =>
              p.id === id ? { ...p, ...updates } : p
            ),
            currentProject:
              state.currentProject?.id === id
                ? { ...state.currentProject, ...updates }
                : state.currentProject,
          })),

        removeProject: (id) =>
          set((state) => ({
            projects: state.projects.filter((p) => p.id !== id),
            currentProject:
              state.currentProject?.id === id ? null : state.currentProject,
          })),

        // Document actions
        setDocuments: (documents) =>
          set({ currentProjectDocuments: documents }),

        addDocument: (document) =>
          set((state) => ({
            currentProjectDocuments: [document, ...state.currentProjectDocuments],
          })),

        updateDocument: (id, updates) =>
          set((state) => ({
            currentProjectDocuments: state.currentProjectDocuments.map((d) =>
              d.id === id ? { ...d, ...updates } : d
            ),
          })),

        removeDocument: (id) =>
          set((state) => ({
            currentProjectDocuments: state.currentProjectDocuments.filter(
              (d) => d.id !== id
            ),
            selectedDocumentId:
              state.selectedDocumentId === id ? null : state.selectedDocumentId,
          })),

        // Memory actions
        setMemories: (memories) => set({ currentProjectMemories: memories }),

        addMemory: (memory) =>
          set((state) => ({
            currentProjectMemories: [memory, ...state.currentProjectMemories],
          })),

        removeMemory: (id) =>
          set((state) => ({
            currentProjectMemories: state.currentProjectMemories.filter(
              (m) => m.id !== id
            ),
          })),

        // Session actions
        setSessions: (sessions) => set({ currentProjectSessions: sessions }),

        // UI actions
        setLoading: (isLoading) => set({ isLoading }),
        setSidebarOpen: (isSidebarOpen) => set({ isSidebarOpen }),
        setSelectedDocument: (selectedDocumentId) => set({ selectedDocumentId }),
        setUploadProgress: (uploadProgress) => set({ uploadProgress }),
        setError: (error) => set({ error }),

        clearCurrentProject: () =>
          set({
            currentProject: null,
            currentProjectDocuments: [],
            currentProjectMemories: [],
            currentProjectSessions: [],
            selectedDocumentId: null,
          }),
      }),
      {
        name: "project-store",
        partialize: (state) => ({
          // Only persist UI preferences
          isSidebarOpen: state.isSidebarOpen,
        }),
      }
    ),
    { name: "ProjectStore" }
  )
);

// ============================================
// Selectors
// ============================================

export const useCurrentProject = () =>
  useProjectStore((state) => state.currentProject);

export const useProjects = () => useProjectStore((state) => state.projects);

export const useProjectDocuments = () =>
  useProjectStore((state) => state.currentProjectDocuments);

export const useProjectMemories = () =>
  useProjectStore((state) => state.currentProjectMemories);

export const useProjectSessions = () =>
  useProjectStore((state) => state.currentProjectSessions);

export const useProjectLoading = () =>
  useProjectStore((state) => state.isLoading);

export const useProjectError = () => useProjectStore((state) => state.error);

export const useProjectSidebar = () =>
  useProjectStore((state) => ({
    isOpen: state.isSidebarOpen,
    toggle: () => state.setSidebarOpen(!state.isSidebarOpen),
    open: () => state.setSidebarOpen(true),
    close: () => state.setSidebarOpen(false),
  }));

export default useProjectStore;
