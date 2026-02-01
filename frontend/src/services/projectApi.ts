/**
 * Project API Service
 *
 * API client for project workspace operations.
 */

import {
  API_BASE_URL,
  API_TIMEOUTS,
  handleApiResponse,
  fetchWithTimeout,
} from "../config/api";
import type {
  Project,
  ProjectSummary,
  ProjectDocument,
  ProjectMemory,
  ProjectSession,
  ProjectSettings,
  ContentStrategy,
  MemoryType,
} from "../stores/projectStore";

// ============================================
// Request/Response Types
// ============================================

export interface CreateProjectRequest {
  name: string;
  description?: string;
  icon?: string;
  settings?: Partial<ProjectSettings>;
}

export interface UpdateProjectRequest {
  name?: string;
  description?: string;
  icon?: string;
  settings?: Partial<ProjectSettings>;
}

export interface CreateMemoryRequest {
  memory_type: MemoryType;
  content: string;
  source_message_id?: string;
  confidence?: number;
  expires_at?: string;
}

interface ApiResponse<T> {
  success: boolean;
  data: T;
  message?: string;
}

interface ListResponse<T> {
  success: boolean;
  data: T[];
  total: number;
}

// ============================================
// Helper Functions
// ============================================

function buildUrl(path: string, params?: Record<string, string | number | boolean | undefined>): string {
  const url = new URL(`${API_BASE_URL}${path}`, window.location.origin);
  if (params) {
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined) {
        url.searchParams.set(key, String(value));
      }
    });
  }
  return url.toString();
}

// ============================================
// Project API
// ============================================

export const projectApi = {
  // ==================== Projects ====================

  /**
   * List all projects
   */
  async list(params?: {
    include_archived?: boolean;
    limit?: number;
    offset?: number;
  }): Promise<ProjectSummary[]> {
    const url = buildUrl("/api/v1/projects", params);
    const response = await fetchWithTimeout(url, {
      method: "GET",
      headers: { "Content-Type": "application/json" },
    });
    const result = await handleApiResponse<ListResponse<ProjectSummary>>(response);
    return result.data;
  },

  /**
   * Get a project by ID
   */
  async get(projectId: string): Promise<Project> {
    const url = buildUrl(`/api/v1/projects/${projectId}`);
    const response = await fetchWithTimeout(url, {
      method: "GET",
      headers: { "Content-Type": "application/json" },
    });
    const result = await handleApiResponse<ApiResponse<Project>>(response);
    return result.data;
  },

  /**
   * Create a new project
   */
  async create(data: CreateProjectRequest): Promise<Project> {
    const url = buildUrl("/api/v1/projects");
    const response = await fetchWithTimeout(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    const result = await handleApiResponse<ApiResponse<Project>>(response);
    return result.data;
  },

  /**
   * Update a project
   */
  async update(projectId: string, data: UpdateProjectRequest): Promise<Project> {
    const url = buildUrl(`/api/v1/projects/${projectId}`);
    const response = await fetchWithTimeout(url, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    const result = await handleApiResponse<ApiResponse<Project>>(response);
    return result.data;
  },

  /**
   * Archive a project
   */
  async archive(projectId: string): Promise<void> {
    const url = buildUrl(`/api/v1/projects/${projectId}/archive`);
    const response = await fetchWithTimeout(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    });
    await handleApiResponse<{ success: boolean }>(response);
  },

  /**
   * Delete a project permanently
   */
  async delete(projectId: string): Promise<void> {
    const url = buildUrl(`/api/v1/projects/${projectId}`);
    const response = await fetchWithTimeout(url, {
      method: "DELETE",
      headers: { "Content-Type": "application/json" },
    });
    await handleApiResponse<{ success: boolean }>(response);
  },

  // ==================== Documents ====================

  /**
   * List documents for a project
   */
  async listDocuments(
    projectId: string,
    status?: string
  ): Promise<ProjectDocument[]> {
    const url = buildUrl(`/api/v1/projects/${projectId}/documents`, { status });
    const response = await fetchWithTimeout(url, {
      method: "GET",
      headers: { "Content-Type": "application/json" },
    });
    const result = await handleApiResponse<ListResponse<ProjectDocument>>(response);
    return result.data;
  },

  /**
   * Upload a document to a project
   */
  async uploadDocument(
    projectId: string,
    file: File,
    options?: {
      contentStrategy?: ContentStrategy;
      onProgress?: (progress: number) => void;
    }
  ): Promise<ProjectDocument> {
    const formData = new FormData();
    formData.append("file", file);

    const params: Record<string, string> = {};
    if (options?.contentStrategy) {
      params.content_strategy = options.contentStrategy;
    }

    const url = buildUrl(`/api/v1/projects/${projectId}/documents`, params);

    // Use XMLHttpRequest for progress tracking
    if (options?.onProgress) {
      return new Promise((resolve, reject) => {
        const xhr = new XMLHttpRequest();

        xhr.upload.addEventListener("progress", (event) => {
          if (event.lengthComputable) {
            const progress = Math.round((event.loaded * 100) / event.total);
            options.onProgress?.(progress);
          }
        });

        xhr.addEventListener("load", () => {
          if (xhr.status >= 200 && xhr.status < 300) {
            try {
              const result = JSON.parse(xhr.responseText) as ApiResponse<ProjectDocument>;
              resolve(result.data);
            } catch {
              reject(new Error("Failed to parse response"));
            }
          } else {
            reject(new Error(`Upload failed with status ${xhr.status}`));
          }
        });

        xhr.addEventListener("error", () => {
          reject(new Error("Upload failed"));
        });

        xhr.open("POST", url);
        xhr.send(formData);
      });
    }

    // Simple fetch for no progress tracking
    const response = await fetchWithTimeout(
      url,
      {
        method: "POST",
        body: formData,
      },
      API_TIMEOUTS.upload
    );
    const result = await handleApiResponse<ApiResponse<ProjectDocument>>(response);
    return result.data;
  },

  /**
   * Get a document by ID
   */
  async getDocument(
    projectId: string,
    documentId: string
  ): Promise<ProjectDocument> {
    const url = buildUrl(`/api/v1/projects/${projectId}/documents/${documentId}`);
    const response = await fetchWithTimeout(url, {
      method: "GET",
      headers: { "Content-Type": "application/json" },
    });
    const result = await handleApiResponse<ApiResponse<ProjectDocument>>(response);
    return result.data;
  },

  /**
   * Delete a document
   */
  async deleteDocument(projectId: string, documentId: string): Promise<void> {
    const url = buildUrl(`/api/v1/projects/${projectId}/documents/${documentId}`);
    const response = await fetchWithTimeout(url, {
      method: "DELETE",
      headers: { "Content-Type": "application/json" },
    });
    await handleApiResponse<{ success: boolean }>(response);
  },

  // ==================== Memories ====================

  /**
   * List memories for a project
   */
  async listMemories(
    projectId: string,
    memoryType?: MemoryType
  ): Promise<ProjectMemory[]> {
    const url = buildUrl(`/api/v1/projects/${projectId}/memories`, {
      memory_type: memoryType,
    });
    const response = await fetchWithTimeout(url, {
      method: "GET",
      headers: { "Content-Type": "application/json" },
    });
    const result = await handleApiResponse<ListResponse<ProjectMemory>>(response);
    return result.data;
  },

  /**
   * Add a memory to a project
   */
  async addMemory(
    projectId: string,
    data: CreateMemoryRequest
  ): Promise<ProjectMemory> {
    const url = buildUrl(`/api/v1/projects/${projectId}/memories`);
    const response = await fetchWithTimeout(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    const result = await handleApiResponse<ApiResponse<ProjectMemory>>(response);
    return result.data;
  },

  /**
   * Delete a memory
   */
  async deleteMemory(projectId: string, memoryId: string): Promise<void> {
    const url = buildUrl(`/api/v1/projects/${projectId}/memories/${memoryId}`);
    const response = await fetchWithTimeout(url, {
      method: "DELETE",
      headers: { "Content-Type": "application/json" },
    });
    await handleApiResponse<{ success: boolean }>(response);
  },

  /**
   * Clean up expired memories
   */
  async cleanupMemories(projectId: string): Promise<void> {
    const url = buildUrl(`/api/v1/projects/${projectId}/memories/cleanup`);
    const response = await fetchWithTimeout(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    });
    await handleApiResponse<{ success: boolean }>(response);
  },

  // ==================== Sessions ====================

  /**
   * List sessions for a project
   */
  async listSessions(
    projectId: string,
    limit?: number
  ): Promise<ProjectSession[]> {
    const url = buildUrl(`/api/v1/projects/${projectId}/sessions`, { limit });
    const response = await fetchWithTimeout(url, {
      method: "GET",
      headers: { "Content-Type": "application/json" },
    });
    const result = await handleApiResponse<ListResponse<ProjectSession>>(response);
    return result.data;
  },

  /**
   * Associate a session with a project
   */
  async associateSession(
    projectId: string,
    sessionId: string
  ): Promise<void> {
    const url = buildUrl(`/api/v1/projects/${projectId}/sessions/${sessionId}`);
    const response = await fetchWithTimeout(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    });
    await handleApiResponse<{ success: boolean }>(response);
  },
};

export default projectApi;
