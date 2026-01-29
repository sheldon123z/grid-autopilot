/**
 * CreateKnowledgeBaseDialog - 创建知识库对话框
 *
 * 支持基本设置和高级配置（分块策略、embedding模型等）。
 */

import { useState, useCallback, useEffect } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { ragflowApi, type CreateDatasetRequest, type ParserConfig } from "@/services/ragflowApi";

// ============================================
// Types
// ============================================

export interface CreateKnowledgeBaseDialogProps {
  /** Whether the dialog is open */
  isOpen: boolean;
  /** Close callback */
  onClose: () => void;
  /** Success callback */
  onSuccess: () => void;
}

interface FormState {
  name: string;
  description: string;
  chunkMethod: string;
  permission: "me" | "team";
  // Advanced config
  chunkTokenNum: number;
  delimiter: string;
  layoutRecognize: boolean;
  useRaptor: boolean;
}

// ============================================
// Constants
// ============================================

const CHUNK_METHODS = [
  { value: "naive", label: "通用", description: "适用于大多数文档类型" },
  { value: "qa", label: "问答对", description: "适用于FAQ、问答格式文档" },
  { value: "paper", label: "论文", description: "适用于学术论文、研究报告" },
  { value: "book", label: "书籍", description: "适用于书籍、长文档" },
  { value: "laws", label: "法规", description: "适用于法律法规、规章制度" },
  { value: "table", label: "表格", description: "适用于Excel、CSV等表格数据" },
  { value: "knowledge-graph", label: "知识图谱", description: "构建实体关系图谱" },
];

const DEFAULT_FORM_STATE: FormState = {
  name: "",
  description: "",
  chunkMethod: "naive",
  permission: "me",
  chunkTokenNum: 256,
  delimiter: "\n!?;。；！？",
  layoutRecognize: true,
  useRaptor: false,
};

// ============================================
// Main Component
// ============================================

export function CreateKnowledgeBaseDialog({
  isOpen,
  onClose,
  onSuccess,
}: CreateKnowledgeBaseDialogProps) {
  const [formState, setFormState] = useState<FormState>(DEFAULT_FORM_STATE);
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Reset form when dialog opens
  useEffect(() => {
    if (isOpen) {
      setFormState(DEFAULT_FORM_STATE);
      setShowAdvanced(false);
      setError(null);
    }
  }, [isOpen]);

  const updateField = useCallback(<K extends keyof FormState>(field: K, value: FormState[K]) => {
    setFormState((prev) => ({ ...prev, [field]: value }));
    setError(null);
  }, []);

  const handleSubmit = useCallback(
    async (e: React.FormEvent) => {
      e.preventDefault();

      if (!formState.name.trim()) {
        setError("请输入知识库名称");
        return;
      }

      setIsSubmitting(true);
      setError(null);

      try {
        const parserConfig: ParserConfig = {
          chunk_token_num: formState.chunkTokenNum,
          delimiter: formState.delimiter,
          layout_recognize: formState.layoutRecognize,
        };

        if (formState.useRaptor) {
          parserConfig.raptor = { use_raptor: true };
        }

        const request: CreateDatasetRequest = {
          name: formState.name.trim(),
          description: formState.description.trim() || undefined,
          chunk_method: formState.chunkMethod,
          permission: formState.permission,
          parser_config: parserConfig,
        };

        await ragflowApi.createDataset(request);
        onSuccess();
      } catch (err) {
        setError(err instanceof Error ? err.message : "创建知识库失败");
      } finally {
        setIsSubmitting(false);
      }
    },
    [formState, onSuccess]
  );

  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      if (e.key === "Escape" && isOpen) {
        onClose();
      }
    },
    [isOpen, onClose]
  );

  useEffect(() => {
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [handleKeyDown]);

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            className="fixed inset-0 bg-black/50 z-50"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
          />

          {/* Dialog */}
          <motion.div
            className="fixed inset-0 z-50 flex items-center justify-center p-4"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
          >
            <motion.div
              className="w-full max-w-lg bg-grid-surface rounded-xl shadow-2xl overflow-hidden"
              initial={{ scale: 0.95, y: 20 }}
              animate={{ scale: 1, y: 0 }}
              exit={{ scale: 0.95, y: 20 }}
              onClick={(e) => e.stopPropagation()}
            >
              {/* Header */}
              <div className="flex items-center justify-between px-6 py-4 border-b border-grid-border">
                <h2 className="text-lg font-semibold text-grid-text">创建知识库</h2>
                <button
                  onClick={onClose}
                  className="p-1 hover:bg-grid-hover rounded transition-colors"
                >
                  <svg className="w-5 h-5 text-grid-text-secondary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </div>

              {/* Form */}
              <form onSubmit={handleSubmit} className="p-6 space-y-4">
                {/* Error Banner */}
                {error && (
                  <div className="p-3 bg-red-50 border border-red-200 rounded-lg">
                    <p className="text-sm text-red-600">{error}</p>
                  </div>
                )}

                {/* Name */}
                <div>
                  <label className="block text-sm font-medium text-grid-text mb-1.5">
                    名称 <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="text"
                    value={formState.name}
                    onChange={(e) => updateField("name", e.target.value)}
                    placeholder="输入知识库名称"
                    className="w-full px-3 py-2 text-sm bg-grid-input border border-grid-border rounded-lg focus:outline-none focus:ring-2 focus:ring-grid-accent focus:border-transparent"
                    autoFocus
                  />
                </div>

                {/* Description */}
                <div>
                  <label className="block text-sm font-medium text-grid-text mb-1.5">描述</label>
                  <textarea
                    value={formState.description}
                    onChange={(e) => updateField("description", e.target.value)}
                    placeholder="可选：描述知识库的用途"
                    rows={2}
                    className="w-full px-3 py-2 text-sm bg-grid-input border border-grid-border rounded-lg resize-none focus:outline-none focus:ring-2 focus:ring-grid-accent focus:border-transparent"
                  />
                </div>

                {/* Chunk Method */}
                <div>
                  <label className="block text-sm font-medium text-grid-text mb-1.5">分块策略</label>
                  <select
                    value={formState.chunkMethod}
                    onChange={(e) => updateField("chunkMethod", e.target.value)}
                    className="w-full px-3 py-2 text-sm bg-grid-input border border-grid-border rounded-lg focus:outline-none focus:ring-2 focus:ring-grid-accent focus:border-transparent"
                  >
                    {CHUNK_METHODS.map((method) => (
                      <option key={method.value} value={method.value}>
                        {method.label} - {method.description}
                      </option>
                    ))}
                  </select>
                </div>

                {/* Permission */}
                <div>
                  <label className="block text-sm font-medium text-grid-text mb-1.5">权限</label>
                  <div className="flex gap-4">
                    <label className="flex items-center gap-2 cursor-pointer">
                      <input
                        type="radio"
                        name="permission"
                        value="me"
                        checked={formState.permission === "me"}
                        onChange={() => updateField("permission", "me")}
                        className="text-grid-accent focus:ring-grid-accent"
                      />
                      <span className="text-sm text-grid-text">仅自己</span>
                    </label>
                    <label className="flex items-center gap-2 cursor-pointer">
                      <input
                        type="radio"
                        name="permission"
                        value="team"
                        checked={formState.permission === "team"}
                        onChange={() => updateField("permission", "team")}
                        className="text-grid-accent focus:ring-grid-accent"
                      />
                      <span className="text-sm text-grid-text">团队共享</span>
                    </label>
                  </div>
                </div>

                {/* Advanced Toggle */}
                <button
                  type="button"
                  onClick={() => setShowAdvanced(!showAdvanced)}
                  className="flex items-center gap-1 text-sm text-grid-accent hover:text-grid-accent-hover"
                >
                  <svg
                    className={`w-4 h-4 transition-transform ${showAdvanced ? "rotate-90" : ""}`}
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                  </svg>
                  高级配置
                </button>

                {/* Advanced Options */}
                <AnimatePresence>
                  {showAdvanced && (
                    <motion.div
                      initial={{ height: 0, opacity: 0 }}
                      animate={{ height: "auto", opacity: 1 }}
                      exit={{ height: 0, opacity: 0 }}
                      className="overflow-hidden"
                    >
                      <div className="space-y-4 pt-2 border-t border-grid-border">
                        {/* Chunk Token Num */}
                        <div>
                          <label className="block text-sm font-medium text-grid-text mb-1.5">
                            分块大小 (Token数)
                          </label>
                          <input
                            type="number"
                            value={formState.chunkTokenNum}
                            onChange={(e) => updateField("chunkTokenNum", parseInt(e.target.value) || 256)}
                            min={64}
                            max={2048}
                            className="w-full px-3 py-2 text-sm bg-grid-input border border-grid-border rounded-lg focus:outline-none focus:ring-2 focus:ring-grid-accent focus:border-transparent"
                          />
                          <p className="mt-1 text-xs text-grid-text-tertiary">建议范围: 128-512</p>
                        </div>

                        {/* Delimiter */}
                        <div>
                          <label className="block text-sm font-medium text-grid-text mb-1.5">分隔符</label>
                          <input
                            type="text"
                            value={formState.delimiter}
                            onChange={(e) => updateField("delimiter", e.target.value)}
                            className="w-full px-3 py-2 text-sm bg-grid-input border border-grid-border rounded-lg focus:outline-none focus:ring-2 focus:ring-grid-accent focus:border-transparent"
                          />
                        </div>

                        {/* Checkboxes */}
                        <div className="space-y-2">
                          <label className="flex items-center gap-2 cursor-pointer">
                            <input
                              type="checkbox"
                              checked={formState.layoutRecognize}
                              onChange={(e) => updateField("layoutRecognize", e.target.checked)}
                              className="rounded text-grid-accent focus:ring-grid-accent"
                            />
                            <span className="text-sm text-grid-text">启用布局识别</span>
                            <span className="text-xs text-grid-text-tertiary">(PDF/图片)</span>
                          </label>
                          <label className="flex items-center gap-2 cursor-pointer">
                            <input
                              type="checkbox"
                              checked={formState.useRaptor}
                              onChange={(e) => updateField("useRaptor", e.target.checked)}
                              className="rounded text-grid-accent focus:ring-grid-accent"
                            />
                            <span className="text-sm text-grid-text">启用 RAPTOR</span>
                            <span className="text-xs text-grid-text-tertiary">(层次化检索)</span>
                          </label>
                        </div>
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>

                {/* Actions */}
                <div className="flex justify-end gap-3 pt-4">
                  <button
                    type="button"
                    onClick={onClose}
                    disabled={isSubmitting}
                    className="px-4 py-2 text-sm font-medium text-grid-text-secondary hover:text-grid-text hover:bg-grid-hover rounded-lg transition-colors disabled:opacity-50"
                  >
                    取消
                  </button>
                  <button
                    type="submit"
                    disabled={isSubmitting || !formState.name.trim()}
                    className="px-4 py-2 text-sm font-medium text-white bg-grid-accent hover:bg-grid-accent-hover rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
                  >
                    {isSubmitting && (
                      <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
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
                    )}
                    {isSubmitting ? "创建中..." : "创建"}
                  </button>
                </div>
              </form>
            </motion.div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

export default CreateKnowledgeBaseDialog;
