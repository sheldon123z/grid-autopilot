/**
 * FileUploadZone Component
 *
 * Drag-and-drop file upload zone with clipboard paste support.
 */

import {
  useCallback,
  useRef,
  useState,
  type ChangeEvent,
  type ClipboardEvent,
  type DragEvent,
} from "react";
import { Upload, File, Image, FileSpreadsheet, FileText } from "lucide-react";
import type { FileUploadZoneProps, FileCategory } from "./types";
import { getAcceptString, validateFile } from "./types";

const CATEGORY_ICONS: Record<FileCategory, typeof File> = {
  document: FileText,
  image: Image,
  cad: FileSpreadsheet,
  archive: File,
  other: File,
};

export function FileUploadZone({
  onFilesSelected,
  categories,
  maxSize,
  multiple = true,
  compact = false,
  disabled = false,
  className = "",
}: FileUploadZoneProps) {
  const [isDragging, setIsDragging] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleFiles = useCallback(
    (files: FileList | File[]) => {
      setError(null);
      const fileArray = Array.from(files);

      // Validate each file
      const validFiles: File[] = [];
      for (const file of fileArray) {
        const validation = validateFile(file, { categories, maxSize });
        if (validation.valid) {
          validFiles.push(file);
        } else {
          setError(validation.error || "文件验证失败");
          return;
        }
      }

      if (validFiles.length > 0) {
        onFilesSelected(multiple ? validFiles : [validFiles[0]]);
      }
    },
    [onFilesSelected, categories, maxSize, multiple]
  );

  const handleDragOver = useCallback(
    (e: DragEvent<HTMLDivElement | HTMLButtonElement>) => {
      e.preventDefault();
      e.stopPropagation();
      if (!disabled) {
        setIsDragging(true);
      }
    },
    [disabled]
  );

  const handleDragLeave = useCallback((e: DragEvent<HTMLDivElement | HTMLButtonElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  }, []);

  const handleDrop = useCallback(
    (e: DragEvent<HTMLDivElement | HTMLButtonElement>) => {
      e.preventDefault();
      e.stopPropagation();
      setIsDragging(false);

      if (disabled) return;

      const files = e.dataTransfer.files;
      if (files.length > 0) {
        handleFiles(files);
      }
    },
    [disabled, handleFiles]
  );

  const handlePaste = useCallback(
    (e: ClipboardEvent<HTMLDivElement>) => {
      if (disabled) return;

      const items = e.clipboardData.items;
      const files: File[] = [];

      for (let i = 0; i < items.length; i++) {
        const item = items[i];
        if (item.kind === "file") {
          const file = item.getAsFile();
          if (file) {
            files.push(file);
          }
        }
      }

      if (files.length > 0) {
        handleFiles(files);
      }
    },
    [disabled, handleFiles]
  );

  const handleClick = useCallback(() => {
    if (!disabled) {
      inputRef.current?.click();
    }
  }, [disabled]);

  const handleInputChange = useCallback(
    (e: ChangeEvent<HTMLInputElement>) => {
      const files = e.target.files;
      if (files && files.length > 0) {
        handleFiles(files);
      }
      // Reset input so same file can be selected again
      e.target.value = "";
    },
    [handleFiles]
  );

  // Get category icons to show
  const displayCategories = categories || [
    "document",
    "image",
    "cad",
  ] as FileCategory[];

  if (compact) {
    return (
      <div
        className={`relative ${className}`}
        onPaste={handlePaste}
        tabIndex={0}
      >
        <button
          type="button"
          onClick={handleClick}
          disabled={disabled}
          className={`
            flex items-center gap-1.5 px-2 py-1.5 rounded-md text-sm
            transition-colors
            ${
              disabled
                ? "bg-grid-surface/30 text-grid-muted cursor-not-allowed"
                : "bg-grid-surface/50 hover:bg-grid-surface text-grid-text/70 hover:text-grid-text"
            }
            ${isDragging ? "ring-2 ring-cyan-500 bg-cyan-500/10" : ""}
          `}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
        >
          <Upload className="w-4 h-4" />
          <span>附件</span>
        </button>

        <input
          ref={inputRef}
          type="file"
          accept={getAcceptString(categories)}
          multiple={multiple}
          onChange={handleInputChange}
          className="hidden"
          disabled={disabled}
        />

        {error && (
          <div className="absolute left-0 top-full mt-1 px-2 py-1 text-xs text-red-400 bg-red-500/10 rounded whitespace-nowrap">
            {error}
          </div>
        )}
      </div>
    );
  }

  return (
    <div
      className={`relative ${className}`}
      onPaste={handlePaste}
      tabIndex={0}
    >
      <div
        onClick={handleClick}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className={`
          flex flex-col items-center justify-center gap-3 p-6 rounded-lg
          border-2 border-dashed transition-all cursor-pointer
          ${
            disabled
              ? "border-grid-border/30 bg-grid-surface/20 cursor-not-allowed"
              : isDragging
              ? "border-cyan-500 bg-cyan-500/10"
              : "border-grid-border/50 hover:border-grid-border hover:bg-grid-surface/30"
          }
        `}
      >
        <div className="flex items-center gap-2">
          {displayCategories.slice(0, 3).map((cat) => {
            const Icon = CATEGORY_ICONS[cat];
            return (
              <Icon
                key={cat}
                className={`w-6 h-6 ${
                  isDragging ? "text-cyan-400" : "text-grid-muted"
                }`}
              />
            );
          })}
        </div>

        <div className="text-center">
          <p
            className={`text-sm ${
              isDragging ? "text-cyan-400" : "text-grid-text/70"
            }`}
          >
            {isDragging ? "释放以上传文件" : "拖拽文件到此处，或点击选择"}
          </p>
          <p className="text-xs text-grid-muted mt-1">
            支持 PDF、Word、Excel、图片、CAD 等格式
          </p>
        </div>
      </div>

      <input
        ref={inputRef}
        type="file"
        accept={getAcceptString(categories)}
        multiple={multiple}
        onChange={handleInputChange}
        className="hidden"
        disabled={disabled}
      />

      {error && (
        <div className="mt-2 px-3 py-2 text-sm text-red-400 bg-red-500/10 rounded-md">
          {error}
        </div>
      )}
    </div>
  );
}

export default FileUploadZone;
