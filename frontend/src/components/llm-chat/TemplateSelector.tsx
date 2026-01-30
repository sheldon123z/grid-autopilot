/**
 * TemplateSelector Component
 * Grid of prompt templates organized by category
 */

import { useState } from "react";
import { motion } from "framer-motion";
import {
  AlertTriangle,
  Calendar,
  FileText,
  MessageSquare,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { useAppStore } from "../../stores";
import type { LLMTemplate } from "../../types";

// ============================================
// Template Categories
// ============================================

interface CategoryConfig {
  label: string;
  labelZh: string;
  icon: LucideIcon;
  color: string;
  bgColor: string;
}

export const templateCategories: Record<string, CategoryConfig> = {
  diagnosis: {
    label: "Diagnosis",
    labelZh: "故障诊断",
    icon: AlertTriangle,
    color: "text-grid-fcds",
    bgColor: "bg-grid-fcds/10",
  },
  scheduling: {
    label: "Scheduling",
    labelZh: "调度计划",
    icon: Calendar,
    color: "text-grid-isdp",
    bgColor: "bg-grid-isdp/10",
  },
  ticket: {
    label: "Ticket",
    labelZh: "票据生成",
    icon: FileText,
    color: "text-grid-gmcp",
    bgColor: "bg-grid-gmcp/10",
  },
  general: {
    label: "General",
    labelZh: "通用问答",
    icon: MessageSquare,
    color: "text-grid-accent",
    bgColor: "bg-grid-accent/10",
  },
};

// ============================================
// Mock Templates (default)
// ============================================

export const mockTemplates: LLMTemplate[] = [
  {
    name: "fault_diagnosis",
    description: "故障诊断分析模板",
    template: "根据以下告警信息，分析可能的故障原因和处置建议：\n{alarm_info}",
    variables: ["alarm_info"],
    category: "diagnosis",
  },
  {
    name: "scheduling_plan",
    description: "调度计划生成模板",
    template: "生成以下设备的检修调度计划：\n设备：{equipment}\n时间范围：{time_range}\n约束条件：{constraints}",
    variables: ["equipment", "time_range", "constraints"],
    category: "scheduling",
  },
  {
    name: "work_ticket",
    description: "工作票据生成模板",
    template: "生成{ticket_type}工作票，作业内容：{work_content}，涉及设备：{equipment}",
    variables: ["ticket_type", "work_content", "equipment"],
    category: "ticket",
  },
  {
    name: "knowledge_qa",
    description: "知识库问答模板",
    template: "请回答关于电网运行的以下问题：{question}",
    variables: ["question"],
    category: "general",
  },
];

// ============================================
// Template Selector Component
// ============================================

interface TemplateSelectorProps {
  templates: LLMTemplate[];
  onSelect: (template: LLMTemplate) => void;
}

export function TemplateSelector({ templates, onSelect }: TemplateSelectorProps): JSX.Element {
  const { language } = useAppStore();
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);

  const filteredTemplates = selectedCategory
    ? templates.filter((t) => t.category === selectedCategory)
    : templates;

  return (
    <div className="space-y-4">
      {/* Category Tabs */}
      <div className="flex items-center gap-2 flex-wrap">
        <motion.button
          onClick={() => setSelectedCategory(null)}
          className={`
            px-3 py-1.5 text-sm rounded-lg transition-colors
            ${!selectedCategory ? "bg-grid-isdp/15 text-grid-isdp border border-grid-isdp/30" : "text-grid-muted hover:text-grid-text hover:bg-grid-panel border border-transparent"}
          `}
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
        >
          {language === "zh" ? "全部" : "All"}
        </motion.button>
        {Object.entries(templateCategories).map(([key, config]) => {
          const Icon = config.icon;
          return (
            <motion.button
              key={key}
              onClick={() => setSelectedCategory(key)}
              className={`
                flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg transition-colors border
                ${selectedCategory === key ? `${config.bgColor} ${config.color} border-current/30` : "text-grid-muted hover:text-grid-text hover:bg-grid-panel border-transparent"}
              `}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
            >
              <Icon className="w-3.5 h-3.5" />
              {language === "zh" ? config.labelZh : config.label}
            </motion.button>
          );
        })}
      </div>

      {/* Template Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {filteredTemplates.map((template, index) => {
          const category = templateCategories[template.category as keyof typeof templateCategories];
          const Icon = category?.icon || MessageSquare;

          return (
            <motion.button
              key={template.name}
              onClick={() => onSelect(template)}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.05 }}
              className="text-left p-4 rounded-xl transition-all group"
              style={{
                background: "linear-gradient(145deg, rgba(20, 28, 44, 0.8) 0%, rgba(14, 20, 32, 0.7) 100%)",
                border: "1px solid rgba(48, 68, 100, 0.5)",
              }}
              whileHover={{
                borderColor: "rgba(167, 139, 250, 0.4)",
                boxShadow: "0 8px 32px rgba(0, 0, 0, 0.3), 0 0 20px rgba(167, 139, 250, 0.1)",
                y: -2,
              }}
            >
              <div className="flex items-start gap-3">
                <div className={`p-2 rounded-lg ${category?.bgColor || "bg-grid-panel"}`}>
                  <Icon className={`w-4 h-4 ${category?.color || "text-grid-muted"}`} />
                </div>
                <div className="flex-1 min-w-0">
                  <h4 className="text-sm font-medium text-grid-text group-hover:text-grid-isdp transition-colors">
                    {template.name.replace(/_/g, " ")}
                  </h4>
                  <p className="text-xs text-grid-muted mt-1 truncate">{template.description}</p>
                  <div className="flex items-center gap-1 mt-2">
                    {template.variables.slice(0, 3).map((v) => (
                      <span key={v} className="px-1.5 py-0.5 text-2xs bg-grid-bg/50 rounded text-grid-dim border border-grid-border/30">
                        {v}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            </motion.button>
          );
        })}
      </div>
    </div>
  );
}
