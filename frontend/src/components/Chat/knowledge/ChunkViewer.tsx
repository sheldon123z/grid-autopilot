/**
 * ChunkViewer - 文档块查看和编辑组件
 *
 * 显示文档解析后的 chunks，支持查看、编辑和删除
 */

import React, { useCallback, useEffect, useState } from "react";
import { ragflowApi, type Chunk } from "../../../services/ragflowApi";

// ============================================
// Types
// ============================================

export interface ChunkViewerProps {
  /** Dataset ID */
  datasetId: string;
  /** Document ID */
  documentId: string;
  /** Callback when viewer closes */
  onClose: () => void;
  /** Whether the dialog is open */
  isOpen: boolean;
}

interface ChunkItemProps {
  chunk: Chunk;
  index: number;
  onEdit?: (chunk: Chunk) => void;
  onDelete?: (chunkId: string) => void;
  isEditing: boolean;
  onStartEdit: () => void;
  onCancelEdit: () => void;
  onSaveEdit: (content: string) => void;
}

// ============================================
// ChunkItem Component
// ============================================

function ChunkItem({
  chunk,
  index,
  isEditing,
  onStartEdit,
  onCancelEdit,
  onSaveEdit,
  onDelete,
}: ChunkItemProps) {
  const [editContent, setEditContent] = useState(chunk.content);

  const handleSave = useCallback(() => {
    onSaveEdit(editContent);
  }, [editContent, onSaveEdit]);

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      if (e.key === "Escape") {
        onCancelEdit();
      } else if (e.key === "Enter" && e.metaKey) {
        handleSave();
      }
    },
    [onCancelEdit, handleSave]
  );

  return (
    <div className="border border-grid-border rounded-lg overflow-hidden bg-grid-surface">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-2 bg-grid-hover border-b border-grid-border">
        <div className="flex items-center gap-2">
          <span className="text-xs font-medium text-grid-text-secondary">
            #{index + 1}
          </span>
          <span className="text-xs text-grid-text-tertiary">
            {chunk.content.length} chars
          </span>
          {chunk.important_keywords && chunk.important_keywords.length > 0 && (
            <div className="flex items-center gap-1">
              {chunk.important_keywords.slice(0, 3).map((kw, i) => (
                <span
                  key={i}
                  className="px-1.5 py-0.5 text-xs bg-grid-accent/10 text-grid-accent rounded"
                >
                  {kw}
                </span>
              ))}
            </div>
          )}
        </div>
        <div className="flex items-center gap-1">
          {!isEditing && (
            <>
              <button
                onClick={onStartEdit}
                className="p-1.5 text-grid-text-secondary hover:text-grid-text hover:bg-grid-hover rounded transition-colors"
                title="Edit chunk"
              >
                <svg
                  className="w-4 h-4"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
                  />
                </svg>
              </button>
              {onDelete && (
                <button
                  onClick={() => onDelete(chunk.id)}
                  className="p-1.5 text-grid-text-secondary hover:text-red-500 hover:bg-red-50 rounded transition-colors"
                  title="Delete chunk"
                >
                  <svg
                    className="w-4 h-4"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                    />
                  </svg>
                </button>
              )}
            </>
          )}
        </div>
      </div>

      {/* Content */}
      <div className="p-4">
        {isEditing ? (
          <div className="space-y-3">
            <textarea
              value={editContent}
              onChange={(e) => setEditContent(e.target.value)}
              onKeyDown={handleKeyDown}
              className="w-full h-48 px-3 py-2 text-sm border border-grid-border rounded-lg resize-none focus:outline-none focus:ring-2 focus:ring-grid-accent bg-grid-surface text-grid-text"
              placeholder="Enter chunk content..."
              autoFocus
            />
            <div className="flex items-center justify-between">
              <span className="text-xs text-grid-text-tertiary">
                Press Cmd+Enter to save, Escape to cancel
              </span>
              <div className="flex items-center gap-2">
                <button
                  onClick={onCancelEdit}
                  className="px-3 py-1.5 text-sm text-grid-text-secondary hover:text-grid-text border border-grid-border rounded-lg hover:bg-grid-hover transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={handleSave}
                  className="px-3 py-1.5 text-sm text-white bg-grid-accent hover:bg-grid-accent-hover rounded-lg transition-colors"
                >
                  Save
                </button>
              </div>
            </div>
          </div>
        ) : (
          <p className="text-sm text-grid-text whitespace-pre-wrap leading-relaxed">
            {chunk.content}
          </p>
        )}
      </div>

      {/* Metadata */}
      {chunk.document_keyword && (
        <div className="px-4 py-2 border-t border-grid-border bg-grid-hover">
          <span className="text-xs text-grid-text-tertiary">
            Source: {chunk.document_keyword}
          </span>
        </div>
      )}
    </div>
  );
}

// ============================================
// ChunkViewer Component
// ============================================

export function ChunkViewer({
  datasetId,
  documentId,
  isOpen,
  onClose,
}: ChunkViewerProps) {
  const [chunks, setChunks] = useState<Chunk[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [editingChunkId, setEditingChunkId] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState("");

  // Load chunks
  useEffect(() => {
    if (!isOpen) return;

    const loadChunks = async () => {
      setIsLoading(true);
      setError(null);
      try {
        const result = await ragflowApi.listChunks(datasetId, documentId);
        setChunks(result);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load chunks");
      } finally {
        setIsLoading(false);
      }
    };

    loadChunks();
  }, [datasetId, documentId, isOpen]);

  // Filter chunks by search query
  const filteredChunks = searchQuery
    ? chunks.filter(
        (chunk) =>
          chunk.content.toLowerCase().includes(searchQuery.toLowerCase()) ||
          chunk.important_keywords?.some((kw) =>
            kw.toLowerCase().includes(searchQuery.toLowerCase())
          )
      )
    : chunks;

  // Edit handlers
  const handleStartEdit = useCallback((chunkId: string) => {
    setEditingChunkId(chunkId);
  }, []);

  const handleCancelEdit = useCallback(() => {
    setEditingChunkId(null);
  }, []);

  const handleSaveEdit = useCallback(
    async (chunkId: string, content: string) => {
      try {
        await ragflowApi.updateChunk(datasetId, documentId, chunkId, { content });
        setChunks((prev) =>
          prev.map((c) => (c.id === chunkId ? { ...c, content } : c))
        );
        setEditingChunkId(null);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to update chunk");
      }
    },
    [datasetId, documentId]
  );

  const handleDeleteChunk = useCallback(
    async (chunkId: string) => {
      if (!confirm("Are you sure you want to delete this chunk?")) return;

      try {
        await ragflowApi.deleteChunk(datasetId, documentId, chunkId);
        setChunks((prev) => prev.filter((c) => c.id !== chunkId));
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to delete chunk");
      }
    },
    [datasetId, documentId]
  );

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="bg-grid-surface rounded-xl shadow-2xl w-full max-w-4xl max-h-[85vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-grid-border">
          <div>
            <h2 className="text-lg font-semibold text-grid-text">
              Document Chunks
            </h2>
            <p className="text-sm text-grid-text-secondary mt-1">
              {chunks.length} chunks total
              {searchQuery && ` (${filteredChunks.length} matching)`}
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-2 text-grid-text-secondary hover:text-grid-text hover:bg-grid-hover rounded-lg transition-colors"
          >
            <svg
              className="w-5 h-5"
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
        </div>

        {/* Search */}
        <div className="px-6 py-3 border-b border-grid-border">
          <div className="relative">
            <svg
              className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-grid-text-tertiary"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
              />
            </svg>
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search chunks..."
              className="w-full pl-10 pr-4 py-2 text-sm border border-grid-border rounded-lg focus:outline-none focus:ring-2 focus:ring-grid-accent bg-grid-surface text-grid-text placeholder:text-grid-text-tertiary"
            />
          </div>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6">
          {error && (
            <div className="mb-4 p-4 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-sm text-red-600">{error}</p>
            </div>
          )}

          {isLoading ? (
            <div className="flex items-center justify-center py-12">
              <div className="w-8 h-8 border-2 border-grid-accent border-t-transparent rounded-full animate-spin" />
            </div>
          ) : filteredChunks.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-12 text-center">
              <svg
                className="w-12 h-12 text-grid-text-tertiary mb-4"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={1.5}
                  d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                />
              </svg>
              <p className="text-grid-text-secondary">
                {searchQuery
                  ? "No chunks match your search"
                  : "No chunks found for this document"}
              </p>
              <p className="text-sm text-grid-text-tertiary mt-1">
                {searchQuery
                  ? "Try a different search term"
                  : "The document may not have been parsed yet"}
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              {filteredChunks.map((chunk, index) => (
                <ChunkItem
                  key={chunk.id}
                  chunk={chunk}
                  index={index}
                  isEditing={editingChunkId === chunk.id}
                  onStartEdit={() => handleStartEdit(chunk.id)}
                  onCancelEdit={handleCancelEdit}
                  onSaveEdit={(content) => handleSaveEdit(chunk.id, content)}
                  onDelete={handleDeleteChunk}
                />
              ))}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-grid-border bg-grid-hover rounded-b-xl">
          <div className="flex items-center justify-between">
            <span className="text-sm text-grid-text-secondary">
              Total: {chunks.reduce((acc, c) => acc + c.content.length, 0).toLocaleString()} characters
            </span>
            <button
              onClick={onClose}
              className="px-4 py-2 text-sm text-grid-text-secondary hover:text-grid-text border border-grid-border rounded-lg hover:bg-grid-surface transition-colors"
            >
              Close
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default ChunkViewer;
