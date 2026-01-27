import {
  useRef,
  useState,
  useCallback,
  type KeyboardEvent,
  useEffect,
} from "react";
import { Send, Paperclip, X, Image as ImageIcon } from "lucide-react";
import { FileUploadZone, FilePreview } from "../../FileUpload";
import type { UploadFile } from "../../FileUpload";
import { fileUploadApi } from "../../../services/fileUploadApi";

interface ChatInputProps {
  value: string;
  isLoading: boolean;
  isMinimized: boolean;
  isZh: boolean;
  sessionId?: string;
  /** Whether the current model supports vision/images */
  supportsVision?: boolean;
  onChange: (value: string) => void;
  onSend: (fileIds?: string[]) => void;
}

let fileIdCounter = 0;

export function ChatInput({
  value,
  isLoading,
  isMinimized,
  isZh,
  sessionId,
  supportsVision = false,
  onChange,
  onSend,
}: ChatInputProps) {
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const imageInputRef = useRef<HTMLInputElement>(null);
  const [attachedFiles, setAttachedFiles] = useState<UploadFile[]>([]);
  const [showUploadZone, setShowUploadZone] = useState(false);

  const handleKeyPress = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
    // Escape key to blur input
    if (e.key === "Escape") {
      inputRef.current?.blur();
    }
  };

  // Auto-focus input when not minimized
  useEffect(() => {
    if (!isMinimized && !isLoading) {
      inputRef.current?.focus();
    }
  }, [isMinimized, isLoading]);

  // Handle file selection
  const handleFilesSelected = useCallback(
    async (files: File[]) => {
      setShowUploadZone(false);

      // Create upload file entries
      const newFiles: UploadFile[] = files.map((file) => ({
        id: `file-${++fileIdCounter}`,
        file,
        state: "pending" as const,
        progress: 0,
      }));

      setAttachedFiles((prev) => [...prev, ...newFiles]);

      // Upload each file
      for (const uploadFile of newFiles) {
        try {
          // Update state to uploading
          setAttachedFiles((prev) =>
            prev.map((f) =>
              f.id === uploadFile.id ? { ...f, state: "uploading" as const } : f
            )
          );

          // Upload
          const metadata = await fileUploadApi.upload(uploadFile.file, {
            sessionId,
            onProgress: (progress) => {
              setAttachedFiles((prev) =>
                prev.map((f) =>
                  f.id === uploadFile.id ? { ...f, progress } : f
                )
              );
            },
          });

          // Update state to completed
          setAttachedFiles((prev) =>
            prev.map((f) =>
              f.id === uploadFile.id
                ? {
                    ...f,
                    state: "completed" as const,
                    progress: 100,
                    uploadedId: metadata.id,
                  }
                : f
            )
          );
        } catch (error) {
          // Update state to error
          setAttachedFiles((prev) =>
            prev.map((f) =>
              f.id === uploadFile.id
                ? {
                    ...f,
                    state: "error" as const,
                    error:
                      error instanceof Error ? error.message : "上传失败",
                  }
                : f
            )
          );
        }
      }
    },
    [sessionId]
  );

  // Handle file removal
  const handleRemoveFile = useCallback((fileId: string) => {
    setAttachedFiles((prev) => prev.filter((f) => f.id !== fileId));
  }, []);

  // Handle send with files
  const handleSend = useCallback(() => {
    // Get uploaded file IDs
    const uploadedFileIds = attachedFiles
      .filter((f) => f.state === "completed" && f.uploadedId)
      .map((f) => f.uploadedId!);

    // Clear attached files
    setAttachedFiles([]);

    // Send message
    if (uploadedFileIds.length > 0) {
      onSend(uploadedFileIds);
    } else {
      onSend();
    }
  }, [attachedFiles, onSend]);

  // Check if any files are still uploading
  const isUploading = attachedFiles.some((f) => f.state === "uploading");

  // Check if can send
  const canSend = (value.trim() || attachedFiles.some(f => f.state === "completed")) && !isLoading && !isUploading;

  // Handle image button click
  const handleImageClick = useCallback(() => {
    imageInputRef.current?.click();
  }, []);

  // Handle image file selection
  const handleImageSelect = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const files = e.target.files;
      if (files && files.length > 0) {
        handleFilesSelected(Array.from(files));
      }
      // Reset input so same file can be selected again
      e.target.value = "";
    },
    [handleFilesSelected]
  );

  if (isMinimized) return null;

  const sendButtonId = "chat-send-button";
  const inputId = "chat-input-textarea";
  const hintId = "chat-input-hint";
  const disclaimerId = "chat-input-disclaimer";

  return (
    <div
      className="p-3 border-t border-grid-border bg-grid-surface/80"
      role="region"
      aria-label={isZh ? "消息输入区域" : "Message input area"}
    >
      {/* Attached Files */}
      {attachedFiles.length > 0 && (
        <div className="flex flex-wrap gap-2 mb-2">
          {attachedFiles.map((file) => (
            <FilePreview
              key={file.id}
              file={file}
              onRemove={handleRemoveFile}
              compact
            />
          ))}
        </div>
      )}

      {/* Upload Zone (expanded) */}
      {showUploadZone && (
        <div className="mb-2 relative">
          <FileUploadZone
            onFilesSelected={handleFilesSelected}
            multiple
            disabled={isLoading}
          />
          <button
            onClick={() => setShowUploadZone(false)}
            className="absolute top-2 right-2 p-1 hover:bg-grid-surface rounded"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      <div className="relative">
        <textarea
          id={inputId}
          ref={inputRef}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={handleKeyPress}
          placeholder={isZh ? "输入问题..." : "Type your message..."}
          className="w-full px-3 py-2 pr-20 bg-grid-panel border border-grid-border rounded-lg text-xs text-grid-text placeholder-grid-muted resize-none focus:outline-none focus:border-grid-accent focus:ring-2 focus:ring-grid-accent/20"
          rows={2}
          aria-label={isZh ? "输入消息" : "Type your message"}
          aria-describedby={`${hintId} ${disclaimerId}`}
          aria-invalid={false}
          disabled={isLoading}
        />

        {/* Image upload button (only when model supports vision) */}
        {supportsVision && (
          <>
            <input
              ref={imageInputRef}
              type="file"
              accept="image/*"
              multiple
              className="hidden"
              onChange={handleImageSelect}
              aria-hidden="true"
            />
            <button
              onClick={handleImageClick}
              disabled={isLoading}
              className={`
                absolute ${supportsVision ? "right-[4.5rem]" : "right-10"} bottom-2 p-1.5 rounded-lg transition-colors
                ${isLoading
                  ? "text-grid-muted cursor-not-allowed"
                  : "text-grid-muted hover:text-grid-text hover:bg-grid-surface/50"
                }
              `}
              title={isZh ? "上传图片 (支持多模态)" : "Upload image (vision enabled)"}
              aria-label={isZh ? "上传图片" : "Upload image"}
            >
              <ImageIcon className="w-3.5 h-3.5" aria-hidden="true" />
            </button>
          </>
        )}

        {/* Attachment button */}
        <button
          onClick={() => setShowUploadZone(!showUploadZone)}
          disabled={isLoading}
          className={`
            absolute ${supportsVision ? "right-10" : "right-10"} bottom-2 p-1.5 rounded-lg transition-colors
            ${isLoading
              ? "text-grid-muted cursor-not-allowed"
              : "text-grid-muted hover:text-grid-text hover:bg-grid-surface/50"
            }
          `}
          title={isZh ? "添加附件" : "Add attachment"}
          aria-label={isZh ? "添加附件" : "Add attachment"}
        >
          <Paperclip className="w-3.5 h-3.5" aria-hidden="true" />
        </button>

        {/* Send button */}
        <button
          id={sendButtonId}
          onClick={handleSend}
          disabled={!canSend}
          className={`
            absolute right-2 bottom-2 p-1.5 rounded-lg transition-colors
            ${canSend
              ? "bg-grid-accent text-grid-bg hover:bg-grid-accent-bright focus:outline-none focus:ring-2 focus:ring-grid-accent/50"
              : "bg-grid-panel text-grid-muted cursor-not-allowed"
            }
          `}
          title={isZh ? "发送消息 (Enter)" : "Send message (Enter)"}
          aria-label={isZh ? "发送消息" : "Send message"}
          aria-keyshortcuts="Enter"
          aria-disabled={!canSend}
        >
          <Send className="w-3.5 h-3.5" aria-hidden="true" />
        </button>
      </div>
      <div className="flex items-center justify-between mt-1.5">
        <span id={hintId} className="text-2xs text-grid-dim" aria-hidden="true">
          {isZh
            ? "Enter 发送，Shift+Enter 换行"
            : "Enter to send, Shift+Enter for new line"}
        </span>
        <span
          id={disclaimerId}
          className="text-2xs text-grid-dim"
          role="note"
          aria-label={isZh ? "免责声明" : "Disclaimer"}
        >
          {isZh ? "AI 响应仅供参考" : "AI responses for reference"}
        </span>
      </div>
    </div>
  );
}
