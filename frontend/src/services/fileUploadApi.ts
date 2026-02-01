/**
 * File Upload API Service
 *
 * Handles file upload, download, and management.
 */

import { API_BASE_URL, handleApiResponse } from "../config/api";

// ============================================
// Types
// ============================================

export interface FileMetadata {
  id: string;
  filename: string;
  content_type: string;
  size: number;
  checksum: string;
  storage_path: string;
  storage_backend: "local" | "minio" | "s3";
  created_at: string;
  metadata: Record<string, unknown>;
}

export interface UploadOptions {
  sessionId?: string;
  projectId?: string;
  onProgress?: (progress: number) => void;
}

export interface ImageProcessResult {
  success: boolean;
  operation: string;
  result: string;
  metadata: Record<string, unknown>;
}

// ============================================
// API Functions
// ============================================

/**
 * Upload a file.
 */
export async function uploadFile(
  file: File,
  options?: UploadOptions
): Promise<FileMetadata> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    const formData = new FormData();
    formData.append("file", file);

    // Build URL with query params
    const params = new URLSearchParams();
    if (options?.sessionId) {
      params.set("session_id", options.sessionId);
    }
    if (options?.projectId) {
      params.set("project_id", options.projectId);
    }

    const queryString = params.toString();
    const url = `${API_BASE_URL}/api/v1/files/upload${
      queryString ? `?${queryString}` : ""
    }`;

    // Progress handler
    if (options?.onProgress) {
      xhr.upload.addEventListener("progress", (event) => {
        if (event.lengthComputable) {
          const progress = Math.round((event.loaded / event.total) * 100);
          options.onProgress?.(progress);
        }
      });
    }

    // Load handler
    xhr.addEventListener("load", () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          const response = JSON.parse(xhr.responseText);
          if (response.success && response.data) {
            resolve(response.data);
          } else {
            reject(new Error(response.message || "Upload failed"));
          }
        } catch {
          reject(new Error("Failed to parse response"));
        }
      } else {
        try {
          const error = JSON.parse(xhr.responseText);
          reject(new Error(error.detail || `Upload failed: ${xhr.status}`));
        } catch {
          reject(new Error(`Upload failed: ${xhr.status}`));
        }
      }
    });

    // Error handler
    xhr.addEventListener("error", () => {
      reject(new Error("Network error during upload"));
    });

    // Abort handler
    xhr.addEventListener("abort", () => {
      reject(new Error("Upload cancelled"));
    });

    xhr.open("POST", url);
    xhr.send(formData);
  });
}

/**
 * Get file info by ID.
 */
export async function getFileInfo(fileId: string): Promise<FileMetadata> {
  const response = await fetch(`${API_BASE_URL}/api/v1/files/${fileId}`, {
    method: "GET",
    headers: { "Content-Type": "application/json" },
  });
  const result = await handleApiResponse<{ success: boolean; data: FileMetadata }>(
    response
  );
  return result.data;
}

/**
 * Get download URL for a file.
 */
export async function getFileDownloadUrl(
  fileId: string,
  expiresHours = 1
): Promise<string> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/files/${fileId}/url?expires_hours=${expiresHours}`,
    {
      method: "GET",
      headers: { "Content-Type": "application/json" },
    }
  );
  const result = await handleApiResponse<{ success: boolean; url: string }>(
    response
  );
  return result.url;
}

/**
 * Download a file.
 */
export async function downloadFile(fileId: string): Promise<Blob> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/files/${fileId}/download`,
    {
      method: "GET",
    }
  );

  if (!response.ok) {
    throw new Error(`Download failed: ${response.status}`);
  }

  return response.blob();
}

/**
 * Process an image with AI.
 */
export async function processImage(
  fileId: string,
  operation: "describe" | "ocr" | "extract",
  prompt?: string
): Promise<ImageProcessResult> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/files/${fileId}/process-image`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ operation, prompt }),
    }
  );
  return handleApiResponse<ImageProcessResult>(response);
}

/**
 * Delete a file.
 */
export async function deleteFile(fileId: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/v1/files/${fileId}`, {
    method: "DELETE",
    headers: { "Content-Type": "application/json" },
  });
  await handleApiResponse<{ success: boolean }>(response);
}

// ============================================
// Export
// ============================================

export const fileUploadApi = {
  upload: uploadFile,
  getInfo: getFileInfo,
  getDownloadUrl: getFileDownloadUrl,
  download: downloadFile,
  processImage,
  delete: deleteFile,
};

export default fileUploadApi;
