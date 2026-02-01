/**
 * FileUpload Types
 *
 * Type definitions for file upload components.
 */

export type FileCategory = "document" | "image" | "cad" | "archive" | "other";

export interface SupportedFileType {
  extension: string;
  mimeType: string;
  category: FileCategory;
  maxSize?: number; // Override default max size
}

/**
 * Supported file types configuration.
 */
export const SUPPORTED_FILE_TYPES: SupportedFileType[] = [
  // Documents
  { extension: "pdf", mimeType: "application/pdf", category: "document" },
  {
    extension: "doc",
    mimeType: "application/msword",
    category: "document",
  },
  {
    extension: "docx",
    mimeType:
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    category: "document",
  },
  {
    extension: "xls",
    mimeType: "application/vnd.ms-excel",
    category: "document",
  },
  {
    extension: "xlsx",
    mimeType:
      "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    category: "document",
  },
  { extension: "csv", mimeType: "text/csv", category: "document" },
  { extension: "json", mimeType: "application/json", category: "document" },
  { extension: "txt", mimeType: "text/plain", category: "document" },
  { extension: "md", mimeType: "text/markdown", category: "document" },

  // Images
  { extension: "jpg", mimeType: "image/jpeg", category: "image" },
  { extension: "jpeg", mimeType: "image/jpeg", category: "image" },
  { extension: "png", mimeType: "image/png", category: "image" },
  { extension: "gif", mimeType: "image/gif", category: "image" },
  { extension: "webp", mimeType: "image/webp", category: "image" },
  { extension: "svg", mimeType: "image/svg+xml", category: "image" },

  // CAD
  { extension: "dxf", mimeType: "image/vnd.dxf", category: "cad" },
  {
    extension: "dwg",
    mimeType: "application/acad",
    category: "cad",
    maxSize: 100 * 1024 * 1024, // 100MB for CAD
  },

  // Archives
  { extension: "zip", mimeType: "application/zip", category: "archive" },
];

/**
 * Get accept string for file input.
 */
export function getAcceptString(categories?: FileCategory[]): string {
  const types = categories
    ? SUPPORTED_FILE_TYPES.filter((t) => categories.includes(t.category))
    : SUPPORTED_FILE_TYPES;

  return types.map((t) => `.${t.extension}`).join(",");
}

/**
 * Get file category from extension or mime type.
 */
export function getFileCategory(
  filename: string,
  mimeType?: string
): FileCategory {
  const ext = filename.split(".").pop()?.toLowerCase();

  for (const type of SUPPORTED_FILE_TYPES) {
    if (type.extension === ext || type.mimeType === mimeType) {
      return type.category;
    }
  }

  return "other";
}

/**
 * Validate file type and size.
 */
export function validateFile(
  file: File,
  options?: {
    categories?: FileCategory[];
    maxSize?: number;
  }
): { valid: boolean; error?: string } {
  const ext = file.name.split(".").pop()?.toLowerCase();
  const fileType = SUPPORTED_FILE_TYPES.find(
    (t) => t.extension === ext || t.mimeType === file.type
  );

  if (!fileType) {
    return {
      valid: false,
      error: `不支持的文件类型: ${ext || file.type}`,
    };
  }

  if (options?.categories && !options.categories.includes(fileType.category)) {
    return {
      valid: false,
      error: `此处不支持 ${fileType.category} 类型文件`,
    };
  }

  const maxSize = fileType.maxSize || options?.maxSize || 50 * 1024 * 1024;
  if (file.size > maxSize) {
    const sizeMB = Math.round(maxSize / 1024 / 1024);
    return {
      valid: false,
      error: `文件大小超过限制 (最大 ${sizeMB}MB)`,
    };
  }

  return { valid: true };
}

/**
 * Upload state for a file.
 */
export type UploadState = "pending" | "uploading" | "completed" | "error";

/**
 * File with upload state.
 */
export interface UploadFile {
  id: string;
  file: File;
  state: UploadState;
  progress: number;
  uploadedId?: string; // Server-assigned ID after upload
  error?: string;
  previewUrl?: string;
}

/**
 * FileUploadZone props.
 */
export interface FileUploadZoneProps {
  /**
   * Called when files are selected or dropped.
   */
  onFilesSelected: (files: File[]) => void;

  /**
   * Allowed file categories.
   */
  categories?: FileCategory[];

  /**
   * Maximum file size in bytes.
   */
  maxSize?: number;

  /**
   * Allow multiple files.
   */
  multiple?: boolean;

  /**
   * Compact mode (smaller visual).
   */
  compact?: boolean;

  /**
   * Disabled state.
   */
  disabled?: boolean;

  /**
   * Additional class names.
   */
  className?: string;
}

/**
 * FilePreview props.
 */
export interface FilePreviewProps {
  /**
   * Upload file to preview.
   */
  file: UploadFile;

  /**
   * Called when remove button is clicked.
   */
  onRemove: (fileId: string) => void;

  /**
   * Compact mode (smaller visual).
   */
  compact?: boolean;
}
