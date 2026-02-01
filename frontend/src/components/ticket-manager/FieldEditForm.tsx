/**
 * FieldEditForm Component
 * Form for editing ticket fields based on template
 */

import { useState, memo } from "react";
import { motion } from "framer-motion";
import { Save, X } from "lucide-react";
import type { Ticket, TicketTemplate } from "./types";

interface FieldEditFormProps {
  ticket: Ticket;
  template: TicketTemplate;
  onSave: (data: Record<string, unknown>) => void;
  onCancel: () => void;
}

export const FieldEditForm = memo(function FieldEditForm({
  ticket,
  template,
  onSave,
  onCancel,
}: FieldEditFormProps) {
  const [formData, setFormData] = useState<Record<string, unknown>>({ ...ticket.data });

  function handleFieldChange(fieldName: string, value: unknown): void {
    setFormData((prev) => ({ ...prev, [fieldName]: value }));
  }

  function handleSubmit(e: React.FormEvent): void {
    e.preventDefault();
    onSave(formData);
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {template.fields.map((field) => (
        <div key={field.name}>
          <label className="block text-xs text-grid-muted mb-1">
            {field.label}
            {field.required && <span className="text-red-400 ml-1">*</span>}
          </label>
          {field.type === "textarea" ? (
            <textarea
              value={String(formData[field.name] || "")}
              onChange={(e) => handleFieldChange(field.name, e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-grid-surface/50 border border-grid-border/40 text-sm text-grid-text focus:border-purple-500/50 focus:outline-none resize-none"
              rows={3}
              required={field.required}
            />
          ) : field.type === "select" ? (
            <select
              value={String(formData[field.name] || "")}
              onChange={(e) => handleFieldChange(field.name, e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-grid-surface/50 border border-grid-border/40 text-sm text-grid-text focus:border-purple-500/50 focus:outline-none"
              required={field.required}
            >
              <option value="">请选择</option>
              {field.options?.map((opt) => (
                <option key={opt} value={opt}>
                  {opt}
                </option>
              ))}
            </select>
          ) : (
            <input
              type={field.type === "date" ? "date" : field.type === "number" ? "number" : "text"}
              value={String(formData[field.name] || "")}
              onChange={(e) => handleFieldChange(field.name, e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-grid-surface/50 border border-grid-border/40 text-sm text-grid-text focus:border-purple-500/50 focus:outline-none"
              required={field.required}
            />
          )}
        </div>
      ))}
      <div className="flex items-center gap-2 pt-4">
        <motion.button
          type="submit"
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          className="flex-1 btn-primary flex items-center justify-center gap-2 bg-purple-500/20 border-purple-500/40 text-purple-400"
        >
          <Save className="w-4 h-4" />
          保存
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
