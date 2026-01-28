// ============================================
// Task Graph - DAG Visualization & Management
// ============================================
// Electric Control Room v3.0 Design System
// ISDP Platform Theme: #a78bfa Purple
// ============================================

import { useState, useEffect, useCallback, useMemo, useRef, memo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Play,
  Pause,
  RotateCcw,
  Zap,
  GitBranch,
  Clock,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  Loader2,
  Layers,
  Target,
  Activity,
} from "lucide-react";
import { AnimatedGrid } from "../../components/effects";
import { useMobile } from "../../hooks/useMobile";

// ============================================
// Types
// ============================================

interface TaskNode {
  id: string;
  name: string;
  description: string;
  task_type: string;
  status: "pending" | "ready" | "running" | "completed" | "failed" | "cancelled" | "blocked";
  priority: number;
  parent_id: string | null;
  predecessors: string[];
  successors: string[];
  estimated_duration_seconds: number;
  scheduled_start: string | null;
  scheduled_end: string | null;
  progress: number;
}

interface TaskGraph {
  id: string;
  name: string;
  description: string;
  tasks: TaskNode[];
  status: string;
  completion_percentage: number;
  created_at: string;
  updated_at: string;
}

interface GraphSummary {
  id: string;
  name: string;
  status: string;
  task_count: number;
  completion_percentage: number;
  created_at: string;
  updated_at: string;
}

interface Template {
  type: string;
  subtask_count: number;
  resources: string[];
  subtasks: { name: string; type: string; duration: number }[];
}

// ============================================
// Design System Constants
// ============================================

const ISDP_PRIMARY = "#a78bfa";
const ISDP_GLOW = "0 0 20px rgba(167, 139, 250, 0.5), 0 0 40px rgba(167, 139, 250, 0.2)";

const statusConfig = {
  pending: {
    label: "待执行",
    color: "#64748b",
    bgClass: "bg-slate-500/10",
    borderClass: "border-slate-500/30",
    icon: Clock,
    glow: false
  },
  ready: {
    label: "就绪",
    color: "#3b82f6",
    bgClass: "bg-blue-500/10",
    borderClass: "border-blue-500/30",
    icon: CheckCircle2,
    glow: false
  },
  running: {
    label: "执行中",
    color: ISDP_PRIMARY,
    bgClass: "bg-purple-500/20",
    borderClass: "border-purple-500/50",
    icon: Loader2,
    glow: true
  },
  completed: {
    label: "已完成",
    color: "#10b981",
    bgClass: "bg-emerald-500/10",
    borderClass: "border-emerald-500/30",
    icon: CheckCircle2,
    glow: false
  },
  failed: {
    label: "失败",
    color: "#ef4444",
    bgClass: "bg-red-500/10",
    borderClass: "border-red-500/30",
    icon: XCircle,
    glow: false
  },
  cancelled: {
    label: "已取消",
    color: "#6b7280",
    bgClass: "bg-gray-500/10",
    borderClass: "border-gray-500/30",
    icon: XCircle,
    glow: false
  },
  blocked: {
    label: "阻塞",
    color: "#f59e0b",
    bgClass: "bg-amber-500/10",
    borderClass: "border-amber-500/30",
    icon: AlertTriangle,
    glow: false
  },
};

// ============================================
// API Client
// ============================================

const taskGraphApi = {
  async listGraphs(): Promise<{ graphs: GraphSummary[]; total: number }> {
    const res = await fetch("/api/isdp/task-graph/v1/graphs");
    if (!res.ok) throw new Error("Failed to fetch graphs");
    return res.json();
  },

  async getGraph(id: string): Promise<TaskGraph> {
    const res = await fetch(`/api/isdp/task-graph/v1/graphs/${id}`);
    if (!res.ok) throw new Error("Failed to fetch graph");
    return res.json();
  },

  async createGraph(data: {
    name?: string;
    task_type: string;
    equipment_ids: string[];
    priority?: number;
    auto_decompose?: boolean;
  }): Promise<{ graph_id: string }> {
    const res = await fetch("/api/isdp/task-graph/v1/graphs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!res.ok) throw new Error("Failed to create graph");
    return res.json();
  },

  async deleteGraph(id: string): Promise<void> {
    const res = await fetch(`/api/isdp/task-graph/v1/graphs/${id}`, {
      method: "DELETE",
    });
    if (!res.ok) throw new Error("Failed to delete graph");
  },

  async scheduleGraph(id: string): Promise<void> {
    const res = await fetch(`/api/isdp/task-graph/v1/graphs/${id}/schedule`, {
      method: "POST",
    });
    if (!res.ok) throw new Error("Failed to schedule graph");
  },

  async getCriticalPath(id: string): Promise<{
    critical_path: string[];
    total_duration_seconds: number;
    task_details: { id: string; name: string; duration: number }[];
  }> {
    const res = await fetch(`/api/isdp/task-graph/v1/graphs/${id}/critical-path`);
    if (!res.ok) throw new Error("Failed to get critical path");
    return res.json();
  },

  async getTemplates(): Promise<{ templates: Template[] }> {
    const res = await fetch("/api/isdp/task-graph/v1/templates");
    if (!res.ok) throw new Error("Failed to fetch templates");
    return res.json();
  },

  async retryTask(graphId: string, taskId: string): Promise<void> {
    const res = await fetch(`/api/isdp/task-graph/v1/graphs/${graphId}/tasks/${taskId}/retry`, {
      method: "POST",
    });
    if (!res.ok) throw new Error("Failed to retry task");
  },
};

// ============================================
// Animated Number Component
// ============================================

const AnimatedNumber = memo(function AnimatedNumber({
  value,
  suffix = ""
}: {
  value: number;
  suffix?: string
}) {
  const [displayValue, setDisplayValue] = useState(0);
  const startValueRef = useRef(0);

  useEffect(() => {
    const duration = 800;
    const startTime = Date.now();
    startValueRef.current = displayValue;

    const animate = () => {
      const elapsed = Date.now() - startTime;
      const progress = Math.min(elapsed / duration, 1);
      const easeOut = 1 - Math.pow(1 - progress, 3);
      const current = startValueRef.current + (value - startValueRef.current) * easeOut;

      setDisplayValue(Math.round(current));

      if (progress < 1) {
        requestAnimationFrame(animate);
      }
    };

    requestAnimationFrame(animate);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value]);

  return <span>{displayValue}{suffix}</span>;
});

// ============================================
// Status Badge Component
// ============================================

function StatusBadge({ status }: { status: string }) {
  const config = statusConfig[status as keyof typeof statusConfig] || statusConfig.pending;
  const Icon = config.icon;

  return (
    <motion.span
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${config.bgClass} ${config.borderClass}`}
      style={{
        color: config.color,
        boxShadow: config.glow ? `0 0 12px ${config.color}40` : 'none'
      }}
      animate={config.glow ? {
        boxShadow: [
          `0 0 12px ${config.color}40`,
          `0 0 20px ${config.color}60`,
          `0 0 12px ${config.color}40`
        ]
      } : {}}
      transition={{ duration: 2, repeat: Infinity }}
    >
      <Icon className={`w-3 h-3 ${status === 'running' ? 'animate-spin' : ''}`} />
      <span>{config.label}</span>
    </motion.span>
  );
}

// ============================================
// Glowing Button Component
// ============================================

function GlowButton({
  children,
  onClick,
  variant = "primary",
  disabled = false,
  className = "",
}: {
  children: React.ReactNode;
  onClick?: () => void;
  variant?: "primary" | "secondary" | "danger";
  disabled?: boolean;
  className?: string;
}) {
  const baseStyles = "relative px-4 py-2 rounded-lg font-medium text-sm transition-all duration-300 flex items-center gap-2";

  const variantStyles = {
    primary: `bg-purple-500/20 border border-purple-500/50 text-purple-300 hover:bg-purple-500/30 hover:border-purple-400 disabled:opacity-50`,
    secondary: `bg-slate-500/20 border border-slate-500/40 text-slate-300 hover:bg-slate-500/30 disabled:opacity-50`,
    danger: `bg-red-500/20 border border-red-500/40 text-red-300 hover:bg-red-500/30 disabled:opacity-50`,
  };

  return (
    <motion.button
      onClick={onClick}
      disabled={disabled}
      className={`${baseStyles} ${variantStyles[variant]} ${className}`}
      whileHover={!disabled ? { scale: 1.02, boxShadow: variant === 'primary' ? ISDP_GLOW : 'none' } : {}}
      whileTap={!disabled ? { scale: 0.98 } : {}}
    >
      {children}
    </motion.button>
  );
}

// ============================================
// DAG Visualization Component
// ============================================

interface DAGVisualizationProps {
  tasks: TaskNode[];
  criticalPath: string[];
  onTaskClick: (task: TaskNode) => void;
  selectedTaskId: string | null;
}

const DAGVisualization = memo(function DAGVisualization({
  tasks,
  criticalPath,
  onTaskClick,
  selectedTaskId,
}: DAGVisualizationProps) {
  const svgRef = useRef<SVGSVGElement>(null);

  // Calculate node positions using a simple layered layout
  const layout = useMemo(() => {
    if (!tasks.length) return { nodes: [], edges: [], width: 0, height: 0 };

    const nodeWidth = 180;
    const nodeHeight = 80;
    const horizontalGap = 80;
    const verticalGap = 40;

    // Build adjacency list
    const adjacency: Map<string, string[]> = new Map();
    const inDegree: Map<string, number> = new Map();

    tasks.forEach(task => {
      adjacency.set(task.id, task.successors || []);
      inDegree.set(task.id, (task.predecessors || []).length);
    });

    // Topological sort to assign layers
    const layers: string[][] = [];
    const assigned = new Set<string>();

    while (assigned.size < tasks.length) {
      const layer: string[] = [];
      tasks.forEach(task => {
        if (!assigned.has(task.id)) {
          const predecessors = task.predecessors || [];
          if (predecessors.every(p => assigned.has(p))) {
            layer.push(task.id);
          }
        }
      });

      if (layer.length === 0) {
        // Handle cycles or orphans
        tasks.forEach(task => {
          if (!assigned.has(task.id)) layer.push(task.id);
        });
      }

      layer.forEach(id => assigned.add(id));
      layers.push(layer);
    }

    // Calculate positions
    const positions = new Map<string, { x: number; y: number }>();
    const maxLayerSize = Math.max(...layers.map(l => l.length));

    layers.forEach((layer, layerIndex) => {
      const layerHeight = layer.length * (nodeHeight + verticalGap);
      const startY = (maxLayerSize * (nodeHeight + verticalGap) - layerHeight) / 2;

      layer.forEach((taskId, nodeIndex) => {
        positions.set(taskId, {
          x: layerIndex * (nodeWidth + horizontalGap) + 50,
          y: startY + nodeIndex * (nodeHeight + verticalGap) + 50,
        });
      });
    });

    // Generate nodes
    const nodes = tasks.map(task => {
      const pos = positions.get(task.id) || { x: 0, y: 0 };
      return {
        ...task,
        x: pos.x,
        y: pos.y,
        width: nodeWidth,
        height: nodeHeight,
      };
    });

    // Generate edges
    const edges: { from: TaskNode; to: TaskNode; isOnCriticalPath: boolean }[] = [];
    tasks.forEach(task => {
      (task.successors || []).forEach(successorId => {
        const successor = tasks.find(t => t.id === successorId);
        if (successor) {
          edges.push({
            from: task,
            to: successor,
            isOnCriticalPath: criticalPath.includes(task.id) && criticalPath.includes(successorId),
          });
        }
      });
    });

    const width = layers.length * (nodeWidth + horizontalGap) + 100;
    const height = maxLayerSize * (nodeHeight + verticalGap) + 100;

    return { nodes, edges, width, height };
  }, [tasks, criticalPath]);

  if (!tasks.length) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-slate-500">
        <GitBranch className="w-16 h-16 mb-4 opacity-30" />
        <p className="text-lg">选择一个任务图谱查看DAG</p>
      </div>
    );
  }

  return (
    <div className="relative w-full h-full overflow-auto">
      <svg
        ref={svgRef}
        width={Math.max(layout.width, 800)}
        height={Math.max(layout.height, 400)}
        className="min-w-full min-h-full"
      >
        <defs>
          {/* Gradient for edges */}
          <linearGradient id="edge-gradient" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor={ISDP_PRIMARY} stopOpacity="0.2" />
            <stop offset="50%" stopColor={ISDP_PRIMARY} stopOpacity="0.6" />
            <stop offset="100%" stopColor={ISDP_PRIMARY} stopOpacity="0.2" />
          </linearGradient>

          {/* Critical path gradient */}
          <linearGradient id="critical-gradient" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#ef4444" stopOpacity="0.3" />
            <stop offset="50%" stopColor="#ef4444" stopOpacity="0.8" />
            <stop offset="100%" stopColor="#ef4444" stopOpacity="0.3" />
          </linearGradient>

          {/* Glow filter */}
          <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="3" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>

          {/* Arrow marker */}
          <marker
            id="arrowhead"
            markerWidth="10"
            markerHeight="7"
            refX="9"
            refY="3.5"
            orient="auto"
          >
            <polygon
              points="0 0, 10 3.5, 0 7"
              fill={ISDP_PRIMARY}
              opacity="0.6"
            />
          </marker>

          <marker
            id="arrowhead-critical"
            markerWidth="10"
            markerHeight="7"
            refX="9"
            refY="3.5"
            orient="auto"
          >
            <polygon
              points="0 0, 10 3.5, 0 7"
              fill="#ef4444"
              opacity="0.8"
            />
          </marker>
        </defs>

        {/* Edges */}
        <g className="edges">
          {layout.edges.map((edge, index) => {
            const fromPos = layout.nodes.find(n => n.id === edge.from.id);
            const toPos = layout.nodes.find(n => n.id === edge.to.id);
            if (!fromPos || !toPos) return null;

            const startX = fromPos.x + fromPos.width;
            const startY = fromPos.y + fromPos.height / 2;
            const endX = toPos.x;
            const endY = toPos.y + toPos.height / 2;

            const midX = (startX + endX) / 2;
            const path = `M ${startX} ${startY} C ${midX} ${startY}, ${midX} ${endY}, ${endX} ${endY}`;

            return (
              <g key={`edge-${index}`}>
                {/* Edge line */}
                <motion.path
                  d={path}
                  fill="none"
                  stroke={edge.isOnCriticalPath ? "url(#critical-gradient)" : "url(#edge-gradient)"}
                  strokeWidth={edge.isOnCriticalPath ? 3 : 2}
                  markerEnd={edge.isOnCriticalPath ? "url(#arrowhead-critical)" : "url(#arrowhead)"}
                  initial={{ pathLength: 0, opacity: 0 }}
                  animate={{ pathLength: 1, opacity: 1 }}
                  transition={{ duration: 0.5, delay: index * 0.1 }}
                />

                {/* Flowing particle animation */}
                <motion.circle
                  r="3"
                  fill={edge.isOnCriticalPath ? "#ef4444" : ISDP_PRIMARY}
                  filter="url(#glow)"
                >
                  <animateMotion
                    dur={edge.isOnCriticalPath ? "2s" : "3s"}
                    repeatCount="indefinite"
                    path={path}
                  />
                </motion.circle>
              </g>
            );
          })}
        </g>

        {/* Nodes */}
        <g className="nodes">
          {layout.nodes.map((node, index) => {
            const config = statusConfig[node.status as keyof typeof statusConfig] || statusConfig.pending;
            const isSelected = selectedTaskId === node.id;
            const isOnCriticalPath = criticalPath.includes(node.id);

            return (
              <motion.g
                key={node.id}
                initial={{ opacity: 0, scale: 0.8 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.3, delay: index * 0.05 }}
                onClick={() => onTaskClick(node)}
                style={{ cursor: 'pointer' }}
              >
                {/* Node background with glow for running status */}
                <motion.rect
                  x={node.x}
                  y={node.y}
                  width={node.width}
                  height={node.height}
                  rx="12"
                  fill="rgba(15, 23, 42, 0.8)"
                  stroke={isSelected ? ISDP_PRIMARY : isOnCriticalPath ? "#ef4444" : config.color}
                  strokeWidth={isSelected ? 2 : 1}
                  filter={node.status === 'running' ? 'url(#glow)' : 'none'}
                  animate={node.status === 'running' ? {
                    strokeOpacity: [0.5, 1, 0.5],
                  } : {}}
                  transition={{ duration: 2, repeat: Infinity }}
                />

                {/* Critical path indicator */}
                {isOnCriticalPath && (
                  <motion.rect
                    x={node.x}
                    y={node.y}
                    width={node.width}
                    height={node.height}
                    rx="12"
                    fill="none"
                    stroke="#ef4444"
                    strokeWidth="2"
                    strokeDasharray="4 4"
                    animate={{ strokeDashoffset: [0, -8] }}
                    transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                  />
                )}

                {/* Task name */}
                <text
                  x={node.x + 12}
                  y={node.y + 24}
                  fill="#e2e8f0"
                  fontSize="13"
                  fontWeight="600"
                  className="font-sans"
                >
                  {node.name.length > 18 ? node.name.slice(0, 18) + "..." : node.name}
                </text>

                {/* Task type */}
                <text
                  x={node.x + 12}
                  y={node.y + 44}
                  fill="#64748b"
                  fontSize="11"
                  className="font-mono"
                >
                  {node.task_type}
                </text>

                {/* Status indicator */}
                <circle
                  cx={node.x + node.width - 20}
                  cy={node.y + 20}
                  r="6"
                  fill={config.color}
                  opacity="0.8"
                >
                  {node.status === 'running' && (
                    <animate
                      attributeName="r"
                      values="6;8;6"
                      dur="1.5s"
                      repeatCount="indefinite"
                    />
                  )}
                </circle>

                {/* Progress bar for running tasks */}
                {node.status === 'running' && node.progress > 0 && (
                  <g>
                    <rect
                      x={node.x + 12}
                      y={node.y + node.height - 16}
                      width={node.width - 24}
                      height="4"
                      rx="2"
                      fill="rgba(100, 116, 139, 0.3)"
                    />
                    <motion.rect
                      x={node.x + 12}
                      y={node.y + node.height - 16}
                      width={(node.width - 24) * (node.progress / 100)}
                      height="4"
                      rx="2"
                      fill={ISDP_PRIMARY}
                      initial={{ width: 0 }}
                      animate={{ width: (node.width - 24) * (node.progress / 100) }}
                    />
                  </g>
                )}

                {/* Duration badge */}
                <text
                  x={node.x + 12}
                  y={node.y + node.height - 8}
                  fill="#64748b"
                  fontSize="10"
                  className="font-mono"
                >
                  {Math.round(node.estimated_duration_seconds / 60)}min
                </text>
              </motion.g>
            );
          })}
        </g>
      </svg>
    </div>
  );
});

// ============================================
// Task Detail Panel Component
// ============================================

interface TaskDetailPanelProps {
  task: TaskNode | null;
  graphId: string;
  onRetry: (taskId: string) => void;
  onClose: () => void;
}

function TaskDetailPanel({ task, graphId: _graphId, onRetry, onClose }: TaskDetailPanelProps) {
  if (!task) return null;

  // Config can be used for extending with status-specific styling
  const _config = statusConfig[task.status as keyof typeof statusConfig] || statusConfig.pending;

  return (
    <motion.div
      initial={{ opacity: 0, x: 20 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: 20 }}
      className="absolute right-4 top-4 bottom-4 w-80 bg-slate-900/90 backdrop-blur-xl border border-purple-500/20 rounded-2xl overflow-hidden"
      style={{ boxShadow: "0 0 40px rgba(167, 139, 250, 0.1)" }}
    >
      {/* Header */}
      <div className="p-4 border-b border-slate-700/50 bg-gradient-to-r from-purple-500/10 to-transparent">
        <div className="flex items-start justify-between">
          <div className="flex-1 min-w-0">
            <h3 className="font-semibold text-white truncate">{task.name}</h3>
            <p className="text-xs text-slate-400 font-mono mt-1">{task.id}</p>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 hover:bg-slate-700/50 rounded-lg transition-colors"
          >
            <XCircle className="w-4 h-4 text-slate-400" />
          </button>
        </div>
      </div>

      {/* Content */}
      <div className="p-4 space-y-4 overflow-y-auto max-h-[calc(100%-140px)]">
        {/* Status */}
        <div className="flex items-center justify-between">
          <span className="text-sm text-slate-400">状态</span>
          <StatusBadge status={task.status} />
        </div>

        {/* Progress for running tasks */}
        {task.status === 'running' && (
          <div className="p-3 rounded-xl bg-purple-500/10 border border-purple-500/20">
            <div className="flex items-center justify-between text-sm mb-2">
              <span className="text-slate-400">执行进度</span>
              <span className="text-purple-300 font-semibold font-mono">{task.progress}%</span>
            </div>
            <div className="h-2 bg-slate-700/50 rounded-full overflow-hidden">
              <motion.div
                className="h-full rounded-full"
                style={{ background: `linear-gradient(90deg, ${ISDP_PRIMARY}, #c084fc)` }}
                initial={{ width: 0 }}
                animate={{ width: `${task.progress}%` }}
                transition={{ duration: 0.5 }}
              />
            </div>
          </div>
        )}

        {/* Description */}
        {task.description && (
          <div>
            <span className="text-sm text-slate-400 block mb-1">描述</span>
            <p className="text-sm text-slate-300">{task.description}</p>
          </div>
        )}

        {/* Details Grid */}
        <div className="grid grid-cols-2 gap-3">
          <div className="p-3 rounded-xl bg-slate-800/50 border border-slate-700/50">
            <span className="text-xs text-slate-500 uppercase tracking-wider">类型</span>
            <p className="text-sm text-slate-200 font-medium mt-1">{task.task_type}</p>
          </div>
          <div className="p-3 rounded-xl bg-slate-800/50 border border-slate-700/50">
            <span className="text-xs text-slate-500 uppercase tracking-wider">优先级</span>
            <p className="text-sm text-slate-200 font-medium mt-1">P{task.priority}</p>
          </div>
          <div className="p-3 rounded-xl bg-slate-800/50 border border-slate-700/50">
            <span className="text-xs text-slate-500 uppercase tracking-wider">预计时长</span>
            <p className="text-sm text-slate-200 font-medium mt-1">
              {Math.round(task.estimated_duration_seconds / 60)}min
            </p>
          </div>
          <div className="p-3 rounded-xl bg-slate-800/50 border border-slate-700/50">
            <span className="text-xs text-slate-500 uppercase tracking-wider">前置任务</span>
            <p className="text-sm text-slate-200 font-medium mt-1">{task.predecessors.length}</p>
          </div>
        </div>

        {/* Execution Log Placeholder */}
        <div>
          <span className="text-sm text-slate-400 block mb-2">执行日志</span>
          <div className="p-3 rounded-xl bg-slate-800/50 border border-slate-700/50 font-mono text-xs text-slate-400 space-y-1 max-h-32 overflow-y-auto">
            <div className="flex gap-2">
              <span className="text-purple-400">[INFO]</span>
              <span>任务已加入执行队列</span>
            </div>
            {task.status === 'running' && (
              <div className="flex gap-2">
                <span className="text-emerald-400">[RUN]</span>
                <span>正在执行中...</span>
              </div>
            )}
            {task.status === 'completed' && (
              <div className="flex gap-2">
                <span className="text-emerald-400">[DONE]</span>
                <span>任务执行完成</span>
              </div>
            )}
            {task.status === 'failed' && (
              <div className="flex gap-2">
                <span className="text-red-400">[ERR]</span>
                <span>任务执行失败</span>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Actions */}
      <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-slate-700/50 bg-slate-900/80 backdrop-blur">
        {task.status === 'failed' && (
          <GlowButton
            onClick={() => onRetry(task.id)}
            variant="primary"
            className="w-full justify-center"
          >
            <RotateCcw className="w-4 h-4" />
            重试任务
          </GlowButton>
        )}
        {task.status === 'running' && (
          <GlowButton
            variant="secondary"
            className="w-full justify-center"
            disabled
          >
            <Loader2 className="w-4 h-4 animate-spin" />
            执行中...
          </GlowButton>
        )}
        {task.status === 'pending' && (
          <GlowButton
            variant="primary"
            className="w-full justify-center"
          >
            <Play className="w-4 h-4" />
            开始执行
          </GlowButton>
        )}
      </div>
    </motion.div>
  );
}

// ============================================
// Graph List Component
// ============================================

function GraphList({
  graphs,
  selectedId,
  onSelect,
  onDelete,
  loading,
}: {
  graphs: GraphSummary[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
  loading: boolean;
}) {
  if (loading) {
    return (
      <div className="flex items-center justify-center h-32">
        <motion.div
          className="w-8 h-8 border-2 border-purple-500/30 border-t-purple-500 rounded-full"
          animate={{ rotate: 360 }}
          transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
        />
      </div>
    );
  }

  if (graphs.length === 0) {
    return (
      <div className="text-center py-8 text-slate-500">
        <Layers className="w-12 h-12 mx-auto mb-3 opacity-30" />
        <p>暂无任务图谱</p>
        <p className="text-sm mt-1 text-slate-600">创建一个新的任务图谱开始</p>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <AnimatePresence>
        {graphs.map((graph, index) => (
          <motion.div
            key={graph.id}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ delay: index * 0.05 }}
            className={`
              p-3 rounded-xl cursor-pointer transition-all duration-300 border
              ${selectedId === graph.id
                ? "bg-purple-500/10 border-purple-500/40"
                : "bg-slate-800/30 border-slate-700/30 hover:bg-slate-800/50 hover:border-slate-600/50"}
            `}
            style={selectedId === graph.id ? { boxShadow: "0 0 20px rgba(167, 139, 250, 0.15)" } : {}}
            onClick={() => onSelect(graph.id)}
          >
            <div className="flex items-center justify-between">
              <h4 className="font-medium text-slate-200 text-sm truncate flex-1">{graph.name}</h4>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  onDelete(graph.id);
                }}
                className="p-1.5 text-slate-500 hover:text-red-400 hover:bg-red-500/10 rounded-lg transition-colors ml-2"
              >
                <XCircle className="w-4 h-4" />
              </button>
            </div>
            <div className="flex items-center gap-3 mt-2 text-xs">
              <span className="text-slate-500 font-mono">{graph.task_count} 任务</span>
              <span className="text-slate-600">|</span>
              <div className="flex items-center gap-1.5">
                <div className="w-16 h-1.5 bg-slate-700 rounded-full overflow-hidden">
                  <motion.div
                    className="h-full bg-gradient-to-r from-purple-500 to-purple-400 rounded-full"
                    initial={{ width: 0 }}
                    animate={{ width: `${graph.completion_percentage}%` }}
                    transition={{ duration: 0.5 }}
                  />
                </div>
                <span className="text-purple-400 font-mono">{Math.round(graph.completion_percentage)}%</span>
              </div>
            </div>
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  );
}

// ============================================
// Control Panel Component
// ============================================

interface ControlPanelProps {
  graph: TaskGraph | null;
  criticalPath: string[];
  onExecute: () => void;
  onPause: () => void;
  onResume: () => void;
  isExecuting: boolean;
  isPaused: boolean;
}

function ControlPanel({
  graph,
  criticalPath,
  onExecute,
  onPause,
  onResume,
  isExecuting,
  isPaused,
}: ControlPanelProps) {
  const stats = useMemo(() => {
    if (!graph) return { total: 0, completed: 0, running: 0, failed: 0 };

    return {
      total: graph.tasks.length,
      completed: graph.tasks.filter(t => t.status === 'completed').length,
      running: graph.tasks.filter(t => t.status === 'running').length,
      failed: graph.tasks.filter(t => t.status === 'failed').length,
    };
  }, [graph]);

  if (!graph) return null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-slate-900/60 backdrop-blur-xl border border-purple-500/20 rounded-2xl p-4"
    >
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-xl bg-purple-500/20">
            <Activity className="w-5 h-5 text-purple-400" />
          </div>
          <div>
            <h3 className="font-semibold text-white">{graph.name}</h3>
            <p className="text-xs text-slate-400 font-mono">{graph.id}</p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {isExecuting ? (
            <>
              {isPaused ? (
                <GlowButton onClick={onResume} variant="primary">
                  <Play className="w-4 h-4" />
                  继续
                </GlowButton>
              ) : (
                <GlowButton onClick={onPause} variant="secondary">
                  <Pause className="w-4 h-4" />
                  暂停
                </GlowButton>
              )}
            </>
          ) : (
            <GlowButton onClick={onExecute} variant="primary">
              <Play className="w-4 h-4" />
              执行图谱
            </GlowButton>
          )}
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-4 gap-3">
        <div className="p-3 rounded-xl bg-slate-800/50 border border-slate-700/30 text-center">
          <div className="text-2xl font-bold text-white font-mono">
            <AnimatedNumber value={stats.total} />
          </div>
          <div className="text-xs text-slate-500 mt-1">总任务</div>
        </div>
        <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-center">
          <div className="text-2xl font-bold text-emerald-400 font-mono">
            <AnimatedNumber value={stats.completed} />
          </div>
          <div className="text-xs text-emerald-500/70 mt-1">已完成</div>
        </div>
        <div className="p-3 rounded-xl bg-purple-500/10 border border-purple-500/20 text-center">
          <div className="text-2xl font-bold text-purple-400 font-mono">
            <AnimatedNumber value={stats.running} />
          </div>
          <div className="text-xs text-purple-500/70 mt-1">执行中</div>
        </div>
        <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/20 text-center">
          <div className="text-2xl font-bold text-red-400 font-mono">
            <AnimatedNumber value={stats.failed} />
          </div>
          <div className="text-xs text-red-500/70 mt-1">失败</div>
        </div>
      </div>

      {/* Progress Bar */}
      <div className="mt-4">
        <div className="flex items-center justify-between text-sm mb-2">
          <span className="text-slate-400">整体进度</span>
          <span className="text-purple-300 font-semibold font-mono">
            <AnimatedNumber value={Math.round(graph.completion_percentage)} suffix="%" />
          </span>
        </div>
        <div className="h-3 bg-slate-800 rounded-full overflow-hidden">
          <motion.div
            className="h-full rounded-full relative"
            style={{
              background: `linear-gradient(90deg, ${ISDP_PRIMARY}, #c084fc, #e879f9)`,
            }}
            initial={{ width: 0 }}
            animate={{ width: `${graph.completion_percentage}%` }}
            transition={{ duration: 0.8, ease: "easeOut" }}
          >
            {/* Shimmer effect */}
            <motion.div
              className="absolute inset-0 bg-gradient-to-r from-transparent via-white/20 to-transparent"
              animate={{ x: ['-100%', '100%'] }}
              transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
            />
          </motion.div>
        </div>
      </div>

      {/* Critical Path Info */}
      {criticalPath.length > 0 && (
        <div className="mt-4 p-3 rounded-xl bg-red-500/5 border border-red-500/20">
          <div className="flex items-center gap-2 text-red-400 text-sm">
            <Zap className="w-4 h-4" />
            <span className="font-medium">关键路径: {criticalPath.length} 任务</span>
          </div>
        </div>
      )}
    </motion.div>
  );
}

// ============================================
// Create Graph Dialog
// ============================================

function CreateGraphDialog({
  isOpen,
  onClose,
  onCreate,
  templates,
}: {
  isOpen: boolean;
  onClose: () => void;
  onCreate: (data: { name: string; task_type: string; equipment_ids: string[] }) => void;
  templates: Template[];
}) {
  const [name, setName] = useState("");
  const [taskType, setTaskType] = useState("inspection");
  const [equipmentIds, setEquipmentIds] = useState("");
  const [useNaturalLanguage, setUseNaturalLanguage] = useState(false);
  const [nlText, setNlText] = useState("");

  const handleSubmit = () => {
    if (useNaturalLanguage) {
      return;
    }
    onCreate({
      name: name || `${taskType}-${Date.now()}`,
      task_type: taskType,
      equipment_ids: equipmentIds.split(",").map((s) => s.trim()).filter(Boolean),
    });
    onClose();
    setName("");
    setTaskType("inspection");
    setEquipmentIds("");
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50">
      <motion.div
        initial={{ opacity: 0, scale: 0.95, y: 20 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.95, y: 20 }}
        className="bg-slate-900/95 backdrop-blur-xl border border-purple-500/20 rounded-2xl p-6 w-full max-w-md"
        style={{ boxShadow: "0 0 60px rgba(167, 139, 250, 0.15)" }}
      >
        <div className="flex items-center gap-3 mb-6">
          <div className="p-2 rounded-xl bg-purple-500/20">
            <GitBranch className="w-5 h-5 text-purple-400" />
          </div>
          <h3 className="text-lg font-semibold text-white">创建任务图谱</h3>
        </div>

        <div className="space-y-4">
          <div className="flex gap-2">
            <button
              onClick={() => setUseNaturalLanguage(false)}
              className={`flex-1 py-2.5 rounded-xl text-sm font-medium transition-all ${
                !useNaturalLanguage
                  ? "bg-purple-500/20 text-purple-300 border border-purple-500/40"
                  : "bg-slate-800/50 text-slate-400 border border-slate-700/30 hover:border-slate-600/50"
              }`}
            >
              模板创建
            </button>
            <button
              onClick={() => setUseNaturalLanguage(true)}
              className={`flex-1 py-2.5 rounded-xl text-sm font-medium transition-all ${
                useNaturalLanguage
                  ? "bg-purple-500/20 text-purple-300 border border-purple-500/40"
                  : "bg-slate-800/50 text-slate-400 border border-slate-700/30 hover:border-slate-600/50"
              }`}
            >
              自然语言
            </button>
          </div>

          {useNaturalLanguage ? (
            <div>
              <label className="block text-sm text-slate-400 mb-2">任务描述</label>
              <textarea
                value={nlText}
                onChange={(e) => setNlText(e.target.value)}
                placeholder="例如：对主变TR-001进行检修作业，包括绝缘检测和油样分析"
                className="w-full px-4 py-3 bg-slate-800/50 border border-slate-700/50 rounded-xl text-slate-200 placeholder-slate-500 focus:outline-none focus:border-purple-500/50 focus:ring-1 focus:ring-purple-500/30 h-28 resize-none transition-all"
              />
            </div>
          ) : (
            <>
              <div>
                <label className="block text-sm text-slate-400 mb-2">图谱名称</label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="可选，留空自动生成"
                  className="w-full px-4 py-3 bg-slate-800/50 border border-slate-700/50 rounded-xl text-slate-200 placeholder-slate-500 focus:outline-none focus:border-purple-500/50 focus:ring-1 focus:ring-purple-500/30 transition-all"
                />
              </div>

              <div>
                <label className="block text-sm text-slate-400 mb-2">任务类型</label>
                <select
                  value={taskType}
                  onChange={(e) => setTaskType(e.target.value)}
                  className="w-full px-4 py-3 bg-slate-800/50 border border-slate-700/50 rounded-xl text-slate-200 focus:outline-none focus:border-purple-500/50 focus:ring-1 focus:ring-purple-500/30 transition-all"
                >
                  {templates.map((t) => (
                    <option key={t.type} value={t.type}>
                      {t.type} ({t.subtask_count} 子任务)
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-sm text-slate-400 mb-2">设备ID (逗号分隔)</label>
                <input
                  type="text"
                  value={equipmentIds}
                  onChange={(e) => setEquipmentIds(e.target.value)}
                  placeholder="例如: TR-001, BR-002"
                  className="w-full px-4 py-3 bg-slate-800/50 border border-slate-700/50 rounded-xl text-slate-200 placeholder-slate-500 focus:outline-none focus:border-purple-500/50 focus:ring-1 focus:ring-purple-500/30 transition-all"
                />
              </div>
            </>
          )}
        </div>

        <div className="flex gap-3 mt-6">
          <GlowButton onClick={onClose} variant="secondary" className="flex-1 justify-center">
            取消
          </GlowButton>
          <GlowButton onClick={handleSubmit} variant="primary" className="flex-1 justify-center">
            创建
          </GlowButton>
        </div>
      </motion.div>
    </div>
  );
}

// ============================================
// Main TaskGraph Page
// ============================================

export function TaskGraph() {
  const [graphs, setGraphs] = useState<GraphSummary[]>([]);
  const [selectedGraph, setSelectedGraph] = useState<TaskGraph | null>(null);
  const [criticalPath, setCriticalPath] = useState<string[]>([]);
  const [templates, setTemplates] = useState<Template[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const [isExecuting, setIsExecuting] = useState(false);
  const [isPaused, setIsPaused] = useState(false);

  const selectedTask = useMemo(() => {
    if (!selectedGraph || !selectedTaskId) return null;
    return selectedGraph.tasks.find(t => t.id === selectedTaskId) || null;
  }, [selectedGraph, selectedTaskId]);

  // Load graphs and templates
  const loadData = useCallback(async () => {
    try {
      setLoading(true);
      const [graphsRes, templatesRes] = await Promise.all([
        taskGraphApi.listGraphs(),
        taskGraphApi.getTemplates(),
      ]);
      setGraphs(graphsRes.graphs);
      setTemplates(templatesRes.templates);
      setError(null);
    } catch (err) {
      setError("无法连接到任务图谱服务");
      console.error("Failed to load data:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Load selected graph details
  const loadGraph = useCallback(async (id: string) => {
    try {
      const graph = await taskGraphApi.getGraph(id);
      setSelectedGraph(graph);
      setSelectedTaskId(null);

      // Load critical path
      try {
        const cp = await taskGraphApi.getCriticalPath(id);
        setCriticalPath(cp.critical_path);
      } catch {
        setCriticalPath([]);
      }
    } catch (err) {
      console.error("Failed to load graph:", err);
    }
  }, []);

  // Create graph
  const handleCreate = async (data: { name: string; task_type: string; equipment_ids: string[] }) => {
    try {
      const result = await taskGraphApi.createGraph({
        ...data,
        auto_decompose: true,
      });
      await loadData();
      loadGraph(result.graph_id);
    } catch (err) {
      console.error("Failed to create graph:", err);
    }
  };

  // Delete graph
  const handleDelete = async (id: string) => {
    if (!window.confirm("确定要删除这个任务图谱吗？")) return;
    try {
      await taskGraphApi.deleteGraph(id);
      if (selectedGraph?.id === id) {
        setSelectedGraph(null);
        setCriticalPath([]);
        setSelectedTaskId(null);
      }
      await loadData();
    } catch (err) {
      console.error("Failed to delete graph:", err);
    }
  };

  // Schedule/Execute graph
  const handleExecute = async () => {
    if (!selectedGraph) return;
    try {
      await taskGraphApi.scheduleGraph(selectedGraph.id);
      setIsExecuting(true);
      setIsPaused(false);
      await loadGraph(selectedGraph.id);
    } catch (err) {
      console.error("Failed to schedule graph:", err);
    }
  };

  const handlePause = () => {
    setIsPaused(true);
  };

  const handleResume = () => {
    setIsPaused(false);
  };

  // Retry task
  const handleRetryTask = async (taskId: string) => {
    if (!selectedGraph) return;
    try {
      await taskGraphApi.retryTask(selectedGraph.id, taskId);
      await loadGraph(selectedGraph.id);
    } catch (err) {
      console.error("Failed to retry task:", err);
    }
  };

  return (
    <div className="relative h-full flex flex-col overflow-hidden">
      {/* Background Effects */}
      <AnimatedGrid
        opacity={0.02}
        color="rgba(167, 139, 250, VAR)"
        animate={true}
      />

      {/* Gradient Overlay */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          background: `
            radial-gradient(ellipse at 20% 20%, rgba(167, 139, 250, 0.05) 0%, transparent 50%),
            radial-gradient(ellipse at 80% 80%, rgba(192, 132, 252, 0.03) 0%, transparent 50%)
          `
        }}
      />

      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="relative z-10 flex items-center justify-between px-6 py-4 border-b border-slate-700/30"
      >
        <div className="flex items-center gap-4">
          <div className="p-2.5 rounded-xl bg-purple-500/20 border border-purple-500/30">
            <GitBranch className="w-6 h-6 text-purple-400" />
          </div>
          <div>
            <h1 className="text-xl font-semibold text-white">任务图谱</h1>
            <p className="text-sm text-slate-400">DAG任务建模与调度管理</p>
          </div>
        </div>
        <GlowButton
          onClick={() => setShowCreateDialog(true)}
          variant="primary"
        >
          <Target className="w-4 h-4" />
          创建图谱
        </GlowButton>
      </motion.div>

      {/* Error Banner */}
      <AnimatePresence>
        {error && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="relative z-10 mx-6 mt-4 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm flex items-center gap-3"
          >
            <AlertTriangle className="w-5 h-5 flex-shrink-0" />
            {error}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Main Content */}
      <div className="relative z-10 flex-1 grid grid-cols-12 gap-4 p-6 min-h-0">
        {/* Sidebar - Graph List */}
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          className="col-span-3 bg-slate-900/60 backdrop-blur-xl border border-purple-500/10 rounded-2xl p-4 overflow-hidden flex flex-col"
        >
          <div className="flex items-center gap-2 mb-4">
            <Layers className="w-5 h-5 text-purple-400" />
            <h3 className="font-medium text-slate-200">图谱列表</h3>
            <span className="ml-auto px-2 py-0.5 rounded-full bg-purple-500/20 text-purple-300 text-xs font-mono">
              {graphs.length}
            </span>
          </div>
          <div className="flex-1 overflow-y-auto pr-1 -mr-1">
            <GraphList
              graphs={graphs}
              selectedId={selectedGraph?.id || null}
              onSelect={loadGraph}
              onDelete={handleDelete}
              loading={loading}
            />
          </div>
        </motion.div>

        {/* Main - DAG Visualization */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.1 }}
          className="col-span-9 bg-slate-900/40 backdrop-blur-xl border border-purple-500/10 rounded-2xl overflow-hidden flex flex-col relative"
        >
          {selectedGraph ? (
            <>
              {/* Control Panel */}
              <div className="p-4 border-b border-slate-700/30">
                <ControlPanel
                  graph={selectedGraph}
                  criticalPath={criticalPath}
                  onExecute={handleExecute}
                  onPause={handlePause}
                  onResume={handleResume}
                  isExecuting={isExecuting}
                  isPaused={isPaused}
                />
              </div>

              {/* DAG Visualization */}
              <div className="flex-1 p-4 overflow-auto">
                <DAGVisualization
                  tasks={selectedGraph.tasks}
                  criticalPath={criticalPath}
                  onTaskClick={(task) => setSelectedTaskId(task.id)}
                  selectedTaskId={selectedTaskId}
                />
              </div>

              {/* Task Detail Panel */}
              <AnimatePresence>
                {selectedTask && (
                  <TaskDetailPanel
                    task={selectedTask}
                    graphId={selectedGraph.id}
                    onRetry={handleRetryTask}
                    onClose={() => setSelectedTaskId(null)}
                  />
                )}
              </AnimatePresence>
            </>
          ) : (
            <div className="flex flex-col items-center justify-center h-full text-slate-500">
              <motion.div
                initial={{ scale: 0.8, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                transition={{ delay: 0.2 }}
              >
                <GitBranch className="w-20 h-20 mb-6 opacity-20" />
              </motion.div>
              <p className="text-lg">选择一个任务图谱查看详情</p>
              <p className="text-sm mt-2 text-slate-600">或创建新的任务图谱开始</p>
            </div>
          )}
        </motion.div>
      </div>

      {/* Create Dialog */}
      <AnimatePresence>
        {showCreateDialog && (
          <CreateGraphDialog
            isOpen={showCreateDialog}
            onClose={() => setShowCreateDialog(false)}
            onCreate={handleCreate}
            templates={templates}
          />
        )}
      </AnimatePresence>
    </div>
  );
}

export default TaskGraph;
