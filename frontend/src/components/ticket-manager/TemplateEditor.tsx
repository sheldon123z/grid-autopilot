/**
 * TemplateEditor Component
 * Form for creating/editing ticket templates
 */

import { useState, memo } from "react";
import { motion } from "framer-motion";
import { Plus, Trash2, Save, X, GripVertical } from "lucide-react";
import type { TicketTemplate, TemplateField, TicketType } from "./types";

interface TemplateEditorProps {
  template: TicketTemplate | null;
  onSave: (template: Partial<TicketTemplate>) => void;
  onCancel: () => void;
}

const fieldTypes = [
  { value: "text", label: "单行文本" },
  { value: "textarea", label: "多行文本" },
  { value: "date", label: "日期" },
  { value: "select", label: "下拉选择" },
  { value: "number", label: "数字" },
] as const;

export const TemplateEditor = memo(function TemplateEditor({
  template,
  onSave,
  onCancel,
}: TemplateEditorProps) {
  const [name, setName] = useState(template?.name || "");
  const [description, setDescription] = useState(template?.description || "");
  const [fields, setFields] = useState<TemplateField[]>(template?.fields || []);

  function addField(): void {
    setFields([
      ...fields,
      {
        name: `field_${Date.now()}`,
        label: "",
        type: "text",
        required: false,
      },
    ]);
  }

  function updateField(index: number, updates: Partial<TemplateField>): void {
    setFields(fields.map((f, i) => (i === index ? { ...f, ...updates } : f)));
  }

  function removeField(index: number): void {
    setFields(fields.filter((_, i) => i !== index));
  }

  function handleSubmit(e: React.FormEvent): void {
    e.preventDefault();
    onSave({
      name,
      description,
      fields,
      type: template?.type || ("work_ticket" as TicketType),
    });
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-xs text-grid-muted mb-1">模板名称</label>
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-grid-surface/50 border border-grid-border/40 text-sm text-grid-text focus:border-purple-500/50 focus:outline-none"
            required
          />
        </div>
        <div>
          <label className="block text-xs text-grid-muted mb-1">模板描述</label>
          <input
            type="text"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-grid-surface/50 border border-grid-border/40 text-sm text-grid-text focus:border-purple-500/50 focus:outline-none"
          />
        </div>
      </div>

      <div>
        <div className="flex items-center justify-between mb-3">
          <label className="text-xs text-grid-muted">字段配置</label>
          <motion.button
            type="button"
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            onClick={addField}
            className="flex items-center gap-1 px-2 py-1 text-xs rounded-lg bg-purple-500/20 border border-purple-500/40 text-purple-400"
          >
            <Plus className="w-3 h-3" />
            添加字段
          </motion.button>
        </div>

        <div className="space-y-3">
          {fields.map((field, index) => (
            <motion.div
              key={field.name}
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              className="p-3 rounded-lg bg-grid-surface/30 border border-grid-border/30"
            >
              <div className="flex items-start gap-3">
                <div className="pt-2 text-grid-dim cursor-move">
                  <GripVertical className="w-4 h-4" />
                </div>
                <div className="flex-1 grid grid-cols-3 gap-3">
                  <input
                    type="text"
                    value={field.label}
                    onChange={(e) => updateField(index, { label: e.target.value })}
                    placeholder="字段名称"
                    className="px-3 py-1.5 rounded-lg bg-grid-surface/50 border border-grid-border/40 text-xs text-grid-text focus:border-purple-500/50 focus:outline-none"
                  />
                  <select
                    value={field.type}
                    onChange={(e) => updateField(index, { type: e.target.value as TemplateField["type"] })}
                    className="px-3 py-1.5 rounded-lg bg-grid-surface/50 border border-grid-border/40 text-xs text-grid-text focus:border-purple-500/50 focus:outline-none"
                  >
                    {fieldTypes.map((t) => (
                      <option key={t.value} value={t.value}>
                        {t.label}
                      </option>
                    ))}
                  </select>
                  <div className="flex items-center justify-between">
                    <label className="flex items-center gap-1.5 text-xs text-grid-muted cursor-pointer">
                      <input
                        type="checkbox"
                        checked={field.required}
                        onChange={(e) => updateField(index, { required: e.target.checked })}
                        className="rounded border-grid-border/50 bg-grid-surface text-purple-500 focus:ring-purple-500"
                      />
                      必填
                    </label>
                    <motion.button
                      type="button"
                      whileHover={{ scale: 1.1 }}
                      whileTap={{ scale: 0.9 }}
                      onClick={() => removeField(index)}
                      className="p-1 text-grid-muted hover:text-red-400"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </motion.button>
                  </div>
                </div>
              </div>
              {field.type === "select" && (
                <div className="mt-2 ml-7">
                  <input
                    type="text"
                    value={field.options?.join(", ") || ""}
                    onChange={(e) =>
                      updateField(index, {
                        options: e.target.value.split(",").map((s) => s.trim()).filter(Boolean),
                      })
                    }
                    placeholder="选项（逗号分隔）"
                    className="w-full px-3 py-1.5 rounded-lg bg-grid-surface/50 border border-grid-border/40 text-xs text-grid-text focus:border-purple-500/50 focus:outline-none"
                  />
                </div>
              )}
            </motion.div>
          ))}

          {fields.length === 0 && (
            <div className="p-4 rounded-lg border border-dashed border-grid-border/40 text-center text-xs text-grid-muted">
              暂无字段，点击上方按钮添加
            </div>
          )}
        </div>
      </div>

      <div className="flex items-center gap-3 pt-4 border-t border-grid-border/30">
        <motion.button
          type="submit"
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          className="flex-1 btn-primary flex items-center justify-center gap-2 bg-purple-500/20 border-purple-500/40 text-purple-400"
        >
          <Save className="w-4 h-4" />
          保存模板
        </motion.button>
        <motion.button
          type="button"
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          onClick={onCancel}
          className="flex-1 btn-secondary flex items-center justify-center gap-2"
        >
          <X className="w-4 h-4" />
          取消
        </motion.button>
      </div>
    </form>
  );
});
