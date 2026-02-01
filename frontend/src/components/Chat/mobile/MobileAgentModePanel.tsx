/**
 * MobileAgentModePanel - 移动端 Agent 模式控制面板
 *
 * 底部 Sheet 风格的 Agent 模式控制界面
 * 特性：
 * - 底部 Sheet 布局
 * - Agent 模式开关
 * - 快捷指令列表
 * - 执行状态指示
 */

import { useCallback } from "react";
import { motion, AnimatePresence, PanInfo } from "framer-motion";
import {
  X,
  Sparkles,
  Zap,
  Search,
  FileSearch,
  AlertTriangle,
  Lightbulb,
  CheckCircle2,
  Clock,
  ChevronRight,
  Info,
} from "lucide-react";
import { useAppStore } from "../../../stores/appStore";

// ============================================
// Types
// ============================================

interface MobileAgentModePanelProps {
  isOpen: boolean;
  agentMode: boolean;
  onToggle: (enabled: boolean) => void;
  onClose: () => void;
  onQuickAction?: (action: string) => void;
}

// ============================================
// Quick Actions
// ============================================

interface QuickAction {
  id: string;
  icon: React.ElementType;
  label: string;
  labelZh: string;
  description: string;
  descriptionZh: string;
  prompt: string;
}

const quickActions: QuickAction[] = [
  {
    id: "deep-research",
    icon: Search,
    label: "Deep Research",
    labelZh: "深度研究",
    description: "Comprehensive analysis of a topic",
    descriptionZh: "全面分析某个主题",
    prompt: "对以下主题进行深度研究和分析：",
  },
  {
    id: "fault-diagnosis",
    icon: AlertTriangle,
    label: "Fault Diagnosis",
    labelZh: "故障诊断",
    description: "Analyze and diagnose system faults",
    descriptionZh: "分析诊断系统故障",
    prompt: "请帮我诊断以下故障现象：",
  },
  {
    id: "knowledge-search",
    icon: FileSearch,
    label: "Knowledge Retrieval",
    labelZh: "知识检索",
    description: "Search regulations and documents",
    descriptionZh: "搜索规程文档",
    prompt: "请帮我查找相关的规程和文档：",
  },
  {
    id: "solution-brainstorm",
    icon: Lightbulb,
    label: "Solution Brainstorm",
    labelZh: "方案头脑风暴",
    description: "Generate and compare solutions",
    descriptionZh: "生成和对比解决方案",
    prompt: "请帮我生成多个解决方案并进行对比：",
  },
];

// ============================================
// Agent Mode Toggle
// ============================================

interface AgentModeToggleProps {
  enabled: boolean;
  onToggle: (enabled: boolean) => void;
  isZh: boolean;
}

function AgentModeToggle({ enabled, onToggle, isZh }: AgentModeToggleProps) {
  return (
    <div
      className={`
        p-4 rounded-2xl border transition-all
        ${enabled
          ? "bg-grid-accent/10 border-grid-accent/30"
          : "bg-grid-panel/60 border-grid-border"
        }
      `}
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div
            className={`
              w-12 h-12 rounded-xl flex items-center justify-center
              ${enabled ? "bg-grid-accent/20" : "bg-grid-panel"}
            `}
          >
            <Sparkles
              size={24}
              className={enabled ? "text-grid-accent" : "text-grid-muted"}
            />
          </div>
          <div>
            <h3
              className={`
                text-base font-semibold
                ${enabled ? "text-grid-accent" : "text-grid-text"}
              `}
            >
              Agent {isZh ? "模式" : "Mode"}
            </h3>
            <p className="text-sm text-grid-muted">
              {isZh ? "多步骤任务自动执行" : "Auto-execute multi-step tasks"}
            </p>
          </div>
        </div>

        {/* Toggle Switch */}
        <button
          onClick={() => onToggle(!enabled)}
          className={`
            relative w-14 h-8 rounded-full transition-colors
            ${enabled
              ? "bg-grid-accent"
              : "bg-grid-border"
            }
          `}
          role="switch"
          aria-checked={enabled}
        >
          <motion.div
            animate={{ x: enabled ? 24 : 4 }}
            transition={{ type: "spring", stiffness: 500, damping: 30 }}
            className="absolute top-1 w-6 h-6 rounded-full bg-white shadow-md"
          />
        </button>
      </div>

      {/* Info */}
      {enabled && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: "auto" }}
          exit={{ opacity: 0, height: 0 }}
          className="mt-4 flex items-start gap-2 p-3 rounded-xl bg-grid-accent/5"
        >
          <Info size={16} className="text-grid-accent flex-shrink-0 mt-0.5" />
          <p className="text-xs text-grid-accent">
            {isZh
              ? "Agent 模式下，AI 将自动分解任务、调用工具、验证结果。关键操作会请求您的确认。"
              : "In Agent mode, AI will automatically decompose tasks, call tools, and verify results. Critical actions will require your confirmation."}
          </p>
        </motion.div>
      )}
    </div>
  );
}

// ============================================
// Quick Action Card
// ============================================

interface QuickActionCardProps {
  action: QuickAction;
  isZh: boolean;
  onClick: () => void;
}

function QuickActionCard({ action, isZh, onClick }: QuickActionCardProps) {
  const Icon = action.icon;

  return (
    <button
      onClick={onClick}
      className={`
        w-full flex items-center gap-3 p-4 rounded-xl
        bg-grid-panel/60 border border-grid-border
        active:bg-grid-panel active:border-grid-border-bright
        transition-colors text-left
      `}
    >
      <div className="w-10 h-10 rounded-xl bg-grid-accent/10 flex items-center justify-center flex-shrink-0">
        <Icon size={20} className="text-grid-accent" />
      </div>
      <div className="flex-1 min-w-0">
        <h4 className="text-sm font-medium text-grid-text">
          {isZh ? action.labelZh : action.label}
        </h4>
        <p className="text-xs text-grid-muted mt-0.5 truncate">
          {isZh ? action.descriptionZh : action.description}
        </p>
      </div>
      <ChevronRight size={18} className="text-grid-dim flex-shrink-0" />
    </button>
  );
}

// ============================================
// Agent Capabilities
// ============================================

interface AgentCapabilitiesProps {
  isZh: boolean;
}

function AgentCapabilities({ isZh }: AgentCapabilitiesProps) {
  const capabilities = [
    {
      icon: Search,
      text: isZh ? "深度信息收集" : "Deep information gathering",
    },
    {
      icon: FileSearch,
      text: isZh ? "知识库检索" : "Knowledge base retrieval",
    },
    {
      icon: Lightbulb,
      text: isZh ? "方案生成与评估" : "Solution generation & evaluation",
    },
    {
      icon: CheckCircle2,
      text: isZh ? "结果验证与闭环" : "Result verification & closure",
    },
    {
      icon: Clock,
      text: isZh ? "异步任务执行" : "Async task execution",
    },
  ];

  return (
    <div className="space-y-2">
      <h4 className="text-sm font-medium text-grid-text px-1">
        {isZh ? "Agent 能力" : "Agent Capabilities"}
      </h4>
      <div className="grid grid-cols-2 gap-2">
        {capabilities.map((cap, i) => (
          <div
            key={i}
            className="flex items-center gap-2 p-2.5 rounded-lg bg-grid-panel/40"
          >
            <cap.icon size={14} className="text-grid-accent flex-shrink-0" />
            <span className="text-xs text-grid-muted truncate">{cap.text}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

// ============================================
// Main Component
// ============================================

export function MobileAgentModePanel({
  isOpen,
  agentMode,
  onToggle,
  onClose,
  onQuickAction,
}: MobileAgentModePanelProps) {
  const { language } = useAppStore();
  const isZh = language === "zh";

  // Drag to close
  const handleDragEnd = useCallback(
    (_event: MouseEvent | TouchEvent | PointerEvent, info: PanInfo) => {
      if (info.velocity.y > 500 || info.offset.y > 100) {
        onClose();
      }
    },
    [onClose]
  );

  const handleQuickAction = useCallback(
    (action: QuickAction) => {
      onToggle(true); // Enable agent mode
      onQuickAction?.(action.prompt);
      onClose();
    },
    [onToggle, onQuickAction, onClose]
  );

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 bg-black/50 z-40"
          />

          {/* Sheet */}
          <motion.div
            initial={{ y: "100%" }}
            animate={{ y: 0 }}
            exit={{ y: "100%" }}
            transition={{ type: "spring", damping: 30, stiffness: 300 }}
            drag="y"
            dragConstraints={{ top: 0, bottom: 0 }}
            dragElastic={{ top: 0, bottom: 0.5 }}
            onDragEnd={handleDragEnd}
            className={`
              fixed bottom-0 left-0 right-0 z-50
              max-h-[85vh] overflow-hidden
              bg-grid-surface rounded-t-3xl
              border-t border-grid-border/60
              flex flex-col
            `}
          >
            {/* Handle */}
            <div className="flex justify-center py-3 flex-shrink-0">
              <div className="w-10 h-1 bg-grid-border rounded-full" />
            </div>

            {/* Header */}
            <div className="flex items-center justify-between px-4 pb-4 flex-shrink-0">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-grid-accent/20 to-grid-isdp/20 flex items-center justify-center">
                  <Zap size={20} className="text-grid-accent" />
                </div>
                <div>
                  <h2 className="text-lg font-semibold text-grid-text">
                    Agent {isZh ? "模式设置" : "Mode Settings"}
                  </h2>
                  <p className="text-xs text-grid-muted">
                    {isZh ? "智能助手高级功能" : "Advanced AI assistant features"}
                  </p>
                </div>
              </div>
              <button
                onClick={onClose}
                className="p-2 rounded-xl text-grid-muted active:text-grid-text active:bg-grid-panel"
              >
                <X size={22} />
              </button>
            </div>

            {/* Content */}
            <div className="flex-1 overflow-y-auto overscroll-contain px-4 pb-4 space-y-6">
              {/* Toggle */}
              <AgentModeToggle
                enabled={agentMode}
                onToggle={onToggle}
                isZh={isZh}
              />

              {/* Capabilities */}
              <AgentCapabilities isZh={isZh} />

              {/* Quick Actions */}
              <div className="space-y-2">
                <h4 className="text-sm font-medium text-grid-text px-1">
                  {isZh ? "快捷指令" : "Quick Actions"}
                </h4>
                <div className="space-y-2">
                  {quickActions.map((action) => (
                    <QuickActionCard
                      key={action.id}
                      action={action}
                      isZh={isZh}
                      onClick={() => handleQuickAction(action)}
                    />
                  ))}
                </div>
              </div>
            </div>

            {/* Footer */}
            <div className="px-4 py-4 border-t border-grid-border/40 flex-shrink-0 safe-area-inset-bottom">
              <button
                onClick={() => {
                  if (!agentMode) {
                    onToggle(true);
                  }
                  onClose();
                }}
                className={`
                  w-full py-3.5 rounded-xl font-medium transition-colors
                  ${agentMode
                    ? "bg-grid-panel text-grid-text"
                    : "bg-grid-accent text-grid-bg"
                  }
                `}
              >
                {agentMode
                  ? (isZh ? "完成设置" : "Done")
                  : (isZh ? "开启 Agent 模式" : "Enable Agent Mode")}
              </button>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

export default MobileAgentModePanel;
