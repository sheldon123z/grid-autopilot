/**
 * DocumentUploader - 文档上传组件
 *
 * 支持拖拽上传、多文件上传、上传进度显示。
 */

import { useState, useCallback, useRef } from "react";
import { ragflowApi, type Document } from "@/services/ragflowApi";

// ============================================
// Types
// ============================================

export interface DocumentUploaderProps {
  /** Dataset ID to upload to */
  datasetId: string;
  /** Callback when upload completes */
  onUploadComplete?: (documents: Document[]) => void;
  /** Custom class name */
  className?: string;
}

interface UploadingFile {
  file: File;
  progress: number;
  status: "pending" | "uploading" | "success" | "error";
  error?: string;
  document?: Document;
}

// ============================================
// Constants
// ============================================

const ACCEPTED_TYPES = [
  ".pdf",
  ".docx",
  ".doc",
  ".txt",
  ".md",
  ".csv",
  ".xlsx",
  ".xls",
  ".pptx",
  ".ppt",
  ".html",
  ".htm",
  ".json",
  ".xml",
];

const MAX_FILE_SIZE = 50 * 1024 * 1024; // 50MB

// ============================================
// Main Component
// ============================================

export function DocumentUploader({
  datasetId,
  onUploadComplete,
  className = "",
}: DocumentUploaderProps) {
  const [isDragging, setIsDragging] = useState(false);
  const [uploadingFiles, setUploadingFiles] = useState<UploadingFile[]>([]);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const updateFileStatus = useCallback(
    (
      index: number,
      updates: Partial<UploadingFile>
    ) => {
      setUploadingFiles((prev) =>
        prev.map((f, i) => (i === index ? { ...f, ...updates } : f))
      );
    },
    []
  );

  const uploadFile = useCallback(
    async (file: File, index: number) => {
      updateFileStatus(index, { status: "uploading", progress: 0 });

      try {
        const document = await ragflowApi.uploadDocument(
          datasetId,
          file,
          (progress) => updateFileStatus(index, { progress })
        );

        updateFileStatus(index, {
          status: "success",
          progress: 100,
          document,
        });

        return document;
      } catch (error) {
        updateFileStatus(index, {
          status: "error",
          error: error instanceof Error ? error.message : "上传失败",
        });
        return null;
      }
    },
    [datasetId, updateFileStatus]
  );

  const processFiles = useCallback(
    async (files: FileList | File[]) => {
      const fileArray = Array.from(files);
      const validFiles: UploadingFile[] = [];
      const errors: string[] = [];

      // Validate files
      for (const file of fileArray) {
        const ext = "." + file.name.split(".").pop()?.toLowerCase();

        if (!ACCEPTED_TYPES.includes(ext)) {
          errors.push(`${file.name}: 不支持的文件类型`);
          continue;
        }

        if (file.size > MAX_FILE_SIZE) {
          errors.push(`${file.name}: 文件过大 (最大 50MB)`);
          continue;
        }

        validFiles.push({
          file,
          progress: 0,
          status: "pending",
        });
      }

      if (errors.length > 0) {
        console.warn("文件验证错误:", errors);
      }

      if (validFiles.length === 0) return;

      // Add to state
      setUploadingFiles((prev) => [...prev, ...validFiles]);
      const startIndex = uploadingFiles.length;

      // Upload all files
      const results = await Promise.all(
        validFiles.map((f, i) => uploadFile(f.file, startIndex + i))
      );

      // Notify completion
      const successfulDocs = results.filter((d): d is Document => d !== null);
      if (successfulDocs.length > 0 && onUploadComplete) {
        onUploadComplete(successfulDocs);
      }
    },
    [uploadFile, uploadingFiles.length, onUploadComplete]
  );

  const handleDragEnter = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  }, []);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      e.stopPropagation();
      setIsDragging(false);

      const files = e.dataTransfer.files;
      if (files.length > 0) {
        processFiles(files);
      }
    },
    [processFiles]
  );

  const handleFileSelect = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const files = e.target.files;
      if (files && files.length > 0) {
        processFiles(files);
      }
      // Reset input
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    },
    [processFiles]
  );

  const handleClick = useCallback(() => {
    fileInputRef.current?.click();
  }, []);

  const removeFile = useCallback((index: number) => {
    setUploadingFiles((prev) => prev.filter((_, i) => i !== index));
  }, []);

  const clearCompleted = useCallback(() => {
    setUploadingFiles((prev) =>
      prev.filter((f) => f.status !== "success" && f.status !== "error")
    );
  }, []);

  const hasCompletedFiles = uploadingFiles.some(
    (f) => f.status === "success" || f.status === "error"
  );

  return (
    <div className={`space-y-4 ${className}`}>
      {/* Drop Zone */}
      <div
        onClick={handleClick}
        onDragEnter={handleDragEnter}
        onDragLeave={handleDragLeave}
        onDragOver={handleDragOver}
        onDrop={handleDrop}
        className={`relative border-2 border-dashed rounded-lg p-6 text-center cursor-pointer transition-all ${
          isDragging
            ? "border-grid-accent bg-grid-accent/5"
            : "border-grid-border hover:border-grid-accent/50 hover:bg-grid-hover/50"
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept={ACCEPTED_TYPES.join(",")}
          onChange={handleFileSelect}
          className="hidden"
        />

        <svg
          className={`mx-auto w-10 h-10 mb-3 ${
            isDragging ? "text-grid-accent" : "text-grid-text-tertiary"
          }`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
          />
        </svg>

        <p className="text-sm text-grid-text mb-1">
          {isDragging ? "松开以上传文件" : "拖拽文件到此处，或点击选择"}
        </p>
        <p className="text-xs text-grid-text-tertiary">
          支持 PDF、Word、Excel、TXT、Markdown 等格式，单文件最大 50MB
        </p>
      </div>

      {/* Upload List */}
      {uploadingFiles.length > 0 && (
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-grid-text">
              上传列表 ({uploadingFiles.length})
            </span>
            {hasCompletedFiles && (
              <button
                onClick={clearCompleted}
                className="text-xs text-grid-accent hover:underline"
              >
                清除已完成
              </button>
            )}
          </div>

          <div className="max-h-48 overflow-y-auto space-y-2">
            {uploadingFiles.map((file, index) => (
              <div
                key={`${file.file.name}-${index}`}
                className="flex items-center gap-3 p-2 bg-grid-surface border border-grid-border rounded-lg"
              >
                {/* Icon */}
                <div className="flex-shrink-0">
                  {file.status === "uploading" ? (
                    <svg
                      className="w-5 h-5 text-grid-accent animate-spin"
                      fill="none"
                      viewBox="0 0 24 24"
                    >
                      <circle
                        className="opacity-25"
                        cx="12"
                        cy="12"
                        r="10"
                        stroke="currentColor"
                        strokeWidth="4"
                      />
                      <path
                        className="opacity-75"
                        fill="currentColor"
                        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                      />
                    </svg>
                  ) : file.status === "success" ? (
                    <svg
                      className="w-5 h-5 text-green-500"
                      fill="none"
                      viewBox="0 0 24 24"
                      stroke="currentColor"
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M5 13l4 4L19 7"
                      />
                    </svg>
                  ) : file.status === "error" ? (
                    <svg
                      className="w-5 h-5 text-red-500"
                      fill="none"
                      viewBox="0 0 24 24"
                      stroke="currentColor"
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M6 18L18 6M6 6l12 12"
                      />
                    </svg>
                  ) : (
                    <svg
                      className="w-5 h-5 text-grid-text-tertiary"
                      fill="none"
                      viewBox="0 0 24 24"
                      stroke="currentColor"
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                      />
                    </svg>
                  )}
                </div>

                {/* File Info */}
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-grid-text truncate">{file.file.name}</p>
                  {file.status === "uploading" && (
                    <div className="mt-1">
                      <div className="h-1 bg-grid-border rounded-full overflow-hidden">
                        <div
                          className="h-full bg-grid-accent transition-all duration-300"
                          style={{ width: `${file.progress}%` }}
                        />
                      </div>
                    </div>
                  )}
                  {file.status === "error" && (
                    <p className="text-xs text-red-500 mt-0.5">{file.error}</p>
                  )}
                </div>

                {/* Size / Remove */}
                <div className="flex items-center gap-2">
                  <span className="text-xs text-grid-text-tertiary">
                    {(file.file.size / 1024 / 1024).toFixed(1)} MB
                  </span>
                  {(file.status === "success" || file.status === "error") && (
                    <button
                      onClick={() => removeFile(index)}
                      className="p-1 hover:bg-grid-hover rounded"
                    >
                      <svg
                        className="w-4 h-4 text-grid-text-secondary"
                        fill="none"
                        viewBox="0 0 24 24"
                        stroke="currentColor"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M6 18L18 6M6 6l12 12"
                        />
                      </svg>
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default DocumentUploader;
