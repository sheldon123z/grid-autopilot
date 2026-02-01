/**
 * FilePreview Component
 *
 * Shows a preview of an uploaded or uploading file with progress indicator.
 */

import { useMemo } from "react";
import {
  File,
  Image,
  FileText,
  FileSpreadsheet,
  X,
  Loader2,
  AlertCircle,
  CheckCircle2,
} from "lucide-react";
import type { FilePreviewProps, FileCategory } from "./types";
import { getFileCategory } from "./types";

const CATEGORY_ICONS: Record<FileCategory, typeof File> = {
  document: FileText,
  image: Image,
  cad: FileSpreadsheet,
  archive: File,
  other: File,
};

function formatFileSize(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

export function FilePreview({ file, onRemove, compact = false }: FilePreviewProps) {
  const category = useMemo(
    () => getFileCategory(file.file.name, file.file.type),
    [file.file.name, file.file.type]
  );

  const Icon = CATEGORY_ICONS[category];
  const isImage = category === "image";

  // Generate preview URL for images
  const previewUrl = useMemo(() => {
    if (isImage && file.file) {
      return URL.createObjectURL(file.file);
    }
    return file.previewUrl;
  }, [isImage, file.file, file.previewUrl]);

  if (compact) {
    return (
      <div
        className={`
          relative flex items-center gap-2 px-2 py-1.5 rounded-md
          bg-grid-surface/50 text-sm
          ${file.state === "error" ? "border border-red-500/30" : ""}
        `}
      >
        {/* Icon or Image Preview */}
        {isImage && previewUrl ? (
          <img
            src={previewUrl}
            alt={file.file.name}
            className="w-5 h-5 rounded object-cover"
          />
        ) : (
          <Icon className="w-4 h-4 text-grid-muted" />
        )}

        {/* Filename */}
        <span className="truncate max-w-[120px]" title={file.file.name}>
          {file.file.name}
        </span>

        {/* Status indicator */}
        {file.state === "uploading" && (
          <Loader2 className="w-3 h-3 text-cyan-400 animate-spin" />
        )}
        {file.state === "completed" && (
          <CheckCircle2 className="w-3 h-3 text-green-400" />
        )}
        {file.state === "error" && (
          <AlertCircle className="w-3 h-3 text-red-400" />
        )}

        {/* Remove button */}
        <button
          onClick={() => onRemove(file.id)}
          className="p-0.5 hover:bg-grid-surface rounded transition-colors"
          title="移除"
        >
          <X className="w-3 h-3" />
        </button>
      </div>
    );
  }

  return (
    <div
      className={`
        relative flex items-start gap-3 p-3 rounded-lg
        bg-grid-surface/50 border border-grid-border/30
        ${file.state === "error" ? "border-red-500/30" : ""}
      `}
    >
      {/* Preview */}
      <div className="flex-shrink-0">
        {isImage && previewUrl ? (
          <img
            src={previewUrl}
            alt={file.file.name}
            className="w-16 h-16 rounded-md object-cover"
          />
        ) : (
          <div className="w-16 h-16 rounded-md bg-grid-surface/50 flex items-center justify-center">
            <Icon className="w-8 h-8 text-grid-muted" />
          </div>
        )}
      </div>

      {/* Info */}
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium truncate" title={file.file.name}>
          {file.file.name}
        </p>
        <p className="text-xs text-grid-muted mt-0.5">
          {formatFileSize(file.file.size)}
        </p>

        {/* Progress bar */}
        {file.state === "uploading" && (
          <div className="mt-2">
            <div className="h-1 bg-grid-surface rounded-full overflow-hidden">
              <div
                className="h-full bg-cyan-500 transition-all duration-300"
                style={{ width: `${file.progress}%` }}
              />
            </div>
            <p className="text-xs text-grid-muted mt-1">{file.progress}%</p>
          </div>
        )}

        {/* Status */}
        {file.state === "completed" && (
          <div className="flex items-center gap-1 mt-1.5">
            <CheckCircle2 className="w-3 h-3 text-green-400" />
            <span className="text-xs text-green-400">上传完成</span>
          </div>
        )}

        {file.state === "error" && (
          <div className="flex items-center gap-1 mt-1.5">
            <AlertCircle className="w-3 h-3 text-red-400" />
            <span className="text-xs text-red-400">
              {file.error || "上传失败"}
            </span>
          </div>
        )}
      </div>

      {/* Remove button */}
      <button
        onClick={() => onRemove(file.id)}
        className="p-1 hover:bg-grid-surface rounded transition-colors"
        title="移除"
      >
        <X className="w-4 h-4" />
      </button>

      {/* Loading overlay */}
      {file.state === "uploading" && (
        <div className="absolute inset-0 bg-grid-bg/30 rounded-lg flex items-center justify-center">
          <Loader2 className="w-6 h-6 text-cyan-400 animate-spin" />
        </div>
      )}
    </div>
  );
}

export default FilePreview;
