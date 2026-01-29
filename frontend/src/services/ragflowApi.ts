/**
 * RAGFlow API Client
 *
 * Provides frontend API client for RAGFlow knowledge base operations.
 * All requests are proxied through the backend Chat Service.
 */

const API_BASE = "/api/v1/ragflow";

// ==================== Types ====================

export interface RAGFlowAPIResponse<T = unknown> {
  success: boolean;
  code: number;
  data: T;
  message?: string;
}

export interface Dataset {
  id: string;
  name: string;
  description?: string;
  chunk_method: string;
  chunk_count: number;
  document_count: number;
  embedding_model: string;
  permission: string;
  create_date: string;
  update_date: string;
}

export interface Document {
  id: string;
  name: string;
  size: number;
  chunk_count: number;
  token_count: number;
  status: "UNSTART" | "RUNNING" | "DONE" | "FAIL";
  progress: number;
  progress_msg?: string;
  create_date: string;
  source_type: string;
}

export interface Chunk {
  id: string;
  content: string;
  available: boolean;
  document_id: string;
  important_keywords?: string;
  positions?: string[];
}

export interface RetrievalResult {
  chunks: Array<{
    id: string;
    content: string;
    similarity: number;
    document_id: string;
    document_name?: string;
    highlight?: string;
  }>;
  total: number;
}

export interface KnowledgeGraph {
  graph: {
    nodes: Array<{
      id: string;
      entity_name: string;
      entity_type: string;
      description?: string;
      pagerank?: number;
    }>;
    edges: Array<{
      source: string;
      target: string;
      description?: string;
      weight?: number;
    }>;
    directed: boolean;
  };
  mind_map?: Record<string, unknown>;
}

export interface ChatAssistant {
  id: string;
  name: string;
  dataset_ids: string[];
  llm_model?: string;
  create_date: string;
}

export interface HealthStatus {
  status: "healthy" | "degraded" | "unhealthy";
  latency_ms?: number;
  circuit_state: string;
  configured: boolean;
  message?: string;
}

// ==================== Request Types ====================

export interface CreateDatasetRequest {
  name: string;
  description?: string;
  embedding_model?: string;
  chunk_method?: string;
  parser_config?: ParserConfig;
  permission?: "me" | "team";
}

export interface ParserConfig {
  chunk_token_num?: number;
  delimiter?: string;
  layout_recognize?: boolean | string;
  raptor?: { use_raptor: boolean };
  entity_types?: string[];
}

export interface RetrievalRequest {
  question: string;
  dataset_ids?: string[];
  document_ids?: string[];
  page?: number;
  page_size?: number;
  similarity_threshold?: number;
  vector_similarity_weight?: number;
  top_k?: number;
  keyword?: boolean;
  highlight?: boolean;
  rerank_id?: string;
  metadata_condition?: MetadataCondition;
}

export interface MetadataCondition {
  conditions: Array<{
    name: string;
    comparison_operator: string;
    value: string;
  }>;
}

// ==================== API Client ====================

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<RAGFlowAPIResponse<T>> {
  const url = `${API_BASE}${path}`;

  const response = await fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail || `Request failed: ${response.status}`);
  }

  return response.json();
}

export const ragflowApi = {
  // ==================== Health Check ====================

  /**
   * Check RAGFlow service health status
   */
  getHealth: async (): Promise<HealthStatus> => {
    const res = await request<HealthStatus>("/health");
    return res.data;
  },

  // ==================== Dataset APIs ====================

  /**
   * Create a new knowledge base
   */
  createDataset: async (data: CreateDatasetRequest): Promise<Dataset> => {
    const res = await request<Dataset>("/datasets", {
      method: "POST",
      body: JSON.stringify(data),
    });
    if (!res.success) {
      throw new Error(res.message || "Failed to create dataset");
    }
    return res.data;
  },

  /**
   * List all knowledge bases
   */
  listDatasets: async (
    page = 1,
    pageSize = 20,
    name?: string
  ): Promise<Dataset[]> => {
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    if (name) params.set("name", name);

    const res = await request<Dataset[]>(`/datasets?${params}`);
    return res.data || [];
  },

  /**
   * Get a specific knowledge base
   */
  getDataset: async (datasetId: string): Promise<Dataset> => {
    const res = await request<Dataset>(`/datasets/${datasetId}`);
    if (!res.success) {
      throw new Error(res.message || "Dataset not found");
    }
    return res.data;
  },

  /**
   * Update knowledge base
   */
  updateDataset: async (
    datasetId: string,
    data: Partial<CreateDatasetRequest>
  ): Promise<Dataset> => {
    const res = await request<Dataset>(`/datasets/${datasetId}`, {
      method: "PUT",
      body: JSON.stringify(data),
    });
    return res.data;
  },

  /**
   * Delete knowledge base
   */
  deleteDataset: async (datasetId: string): Promise<void> => {
    await request(`/datasets/${datasetId}`, { method: "DELETE" });
  },

  // ==================== Document APIs ====================

  /**
   * Upload a document to knowledge base
   */
  uploadDocument: async (
    datasetId: string,
    file: File,
    onProgress?: (progress: number) => void
  ): Promise<Document> => {
    const formData = new FormData();
    formData.append("file", file);

    // Use XMLHttpRequest for progress tracking
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();

      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable && onProgress) {
          onProgress((event.loaded / event.total) * 100);
        }
      };

      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          const response = JSON.parse(xhr.responseText);
          if (response.success) {
            resolve(response.data);
          } else {
            reject(new Error(response.message || "Upload failed"));
          }
        } else {
          reject(new Error(`Upload failed: ${xhr.status}`));
        }
      };

      xhr.onerror = () => reject(new Error("Upload failed"));
      xhr.open("POST", `${API_BASE}/datasets/${datasetId}/documents`);
      xhr.send(formData);
    });
  },

  /**
   * List documents in a knowledge base
   */
  listDocuments: async (
    datasetId: string,
    page = 1,
    pageSize = 30,
    keywords?: string
  ): Promise<Document[]> => {
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    if (keywords) params.set("keywords", keywords);

    const res = await request<Document[]>(
      `/datasets/${datasetId}/documents?${params}`
    );
    return res.data || [];
  },

  /**
   * Delete a document
   */
  deleteDocument: async (
    datasetId: string,
    documentId: string
  ): Promise<void> => {
    await request(`/datasets/${datasetId}/documents/${documentId}`, {
      method: "DELETE",
    });
  },

  // ==================== Chunk APIs ====================

  /**
   * Trigger document parsing
   */
  parseDocuments: async (
    datasetId: string,
    documentIds?: string[]
  ): Promise<void> => {
    await request(`/datasets/${datasetId}/parse`, {
      method: "POST",
      body: JSON.stringify({ document_ids: documentIds }),
    });
  },

  /**
   * Stop document parsing
   */
  stopParsing: async (datasetId: string): Promise<void> => {
    await request(`/datasets/${datasetId}/parse`, { method: "DELETE" });
  },

  /**
   * List chunks of a document
   */
  listChunks: async (
    datasetId: string,
    documentId: string,
    page = 1,
    pageSize = 30,
    keywords?: string
  ): Promise<{ chunks: Chunk[]; total: number }> => {
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    if (keywords) params.set("keywords", keywords);

    const res = await request<{ chunks: Chunk[]; doc: Document; total: number }>(
      `/datasets/${datasetId}/documents/${documentId}/chunks?${params}`
    );
    return { chunks: res.data?.chunks || [], total: res.data?.total || 0 };
  },

  /**
   * Update a chunk
   */
  updateChunk: async (
    datasetId: string,
    documentId: string,
    chunkId: string,
    data: { content?: string; available?: boolean }
  ): Promise<void> => {
    await request(
      `/datasets/${datasetId}/documents/${documentId}/chunks/${chunkId}`,
      {
        method: "PUT",
        body: JSON.stringify(data),
      }
    );
  },

  // ==================== Retrieval APIs ====================

  /**
   * Search for relevant chunks
   */
  retrieve: async (request: RetrievalRequest): Promise<RetrievalResult> => {
    const res = await request<RetrievalResult>("/retrieval", {
      method: "POST",
      body: JSON.stringify(request),
    });
    return res.data || { chunks: [], total: 0 };
  },

  // ==================== GraphRAG APIs ====================

  /**
   * Trigger knowledge graph construction
   */
  runGraphRAG: async (datasetId: string): Promise<void> => {
    await request(`/datasets/${datasetId}/graphrag`, { method: "POST" });
  },

  /**
   * Check knowledge graph construction status
   */
  getGraphRAGStatus: async (
    datasetId: string
  ): Promise<{ status: string; progress?: number }> => {
    const res = await request<{ status: string; progress?: number }>(
      `/datasets/${datasetId}/graphrag/status`
    );
    return res.data;
  },

  /**
   * Get knowledge graph data
   */
  getKnowledgeGraph: async (datasetId: string): Promise<KnowledgeGraph> => {
    const res = await request<KnowledgeGraph>(
      `/datasets/${datasetId}/knowledge-graph`
    );
    return res.data;
  },

  // ==================== Chat APIs ====================

  /**
   * Create a chat assistant
   */
  createChat: async (data: {
    name: string;
    dataset_ids: string[];
    llm_model?: string;
    prompt?: string;
  }): Promise<ChatAssistant> => {
    const res = await request<ChatAssistant>("/chats", {
      method: "POST",
      body: JSON.stringify(data),
    });
    return res.data;
  },

  /**
   * List chat assistants
   */
  listChats: async (page = 1, pageSize = 20): Promise<ChatAssistant[]> => {
    const res = await request<ChatAssistant[]>(
      `/chats?page=${page}&page_size=${pageSize}`
    );
    return res.data || [];
  },

  /**
   * Delete a chat assistant
   */
  deleteChat: async (chatId: string): Promise<void> => {
    await request(`/chats/${chatId}`, { method: "DELETE" });
  },
};

export default ragflowApi;
