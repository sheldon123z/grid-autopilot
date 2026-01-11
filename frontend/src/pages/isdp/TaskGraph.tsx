// ============================================
// Task Graph - DAG Visualization & Management
// ============================================

import { useState, useEffect, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";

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

  async decomposeFromText(text: string): Promise<{ graph_id: string; task_count: number }> {
    const res = await fetch("/api/isdp/task-graph/v1/decompose/text", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    if (!res.ok) throw new Error("Failed to decompose text");
    return res.json();
  },
};

// ============================================
// Status Badge Component
// ============================================

const statusConfig = {
  pending: { label: "待执行", color: "bg-gray-500", icon: "⏳" },
  ready: { label: "就绪", color: "bg-blue-500", icon: "✓" },
  running: { label: "执行中", color: "bg-yellow-500", icon: "▶" },
  completed: { label: "已完成", color: "bg-green-500", icon: "✓" },
  failed: { label: "失败", color: "bg-red-500", icon: "✗" },
  cancelled: { label: "已取消", color: "bg-gray-400", icon: "⊘" },
  blocked: { label: "阻塞", color: "bg-orange-500", icon: "!" },
};

function StatusBadge({ status }: { status: string }) {
  const config = statusConfig[status as keyof typeof statusConfig] || statusConfig.pending;
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs text-white ${config.color}`}>
      <span>{config.icon}</span>
      <span>{config.label}</span>
    </span>
  );
}

// ============================================
// Task Node Component
// ============================================

function TaskNodeCard({
  task,
  isOnCriticalPath,
  onClick,
}: {
  task: TaskNode;
  isOnCriticalPath: boolean;
  onClick: () => void;
}) {
  const priorityColors = ["", "text-red-400", "text-orange-400", "text-yellow-400", "text-green-400", "text-gray-400"];

  return (
    <motion.div
      layout
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      exit={{ opacity: 0, scale: 0.9 }}
      onClick={onClick}
      className={`
        p-3 rounded-lg cursor-pointer transition-all
        ${isOnCriticalPath ? "ring-2 ring-red-500" : ""}
        ${task.status === "completed" ? "bg-green-900/20" : ""}
        ${task.status === "running" ? "bg-yellow-900/20" : ""}
        ${task.status === "failed" ? "bg-red-900/20" : ""}
        ${!["completed", "running", "failed"].includes(task.status) ? "bg-grid-panel" : ""}
        hover:ring-2 hover:ring-grid-accent
      `}
    >
      <div className="flex items-center justify-between mb-2">
        <h4 className="font-medium text-grid-text text-sm truncate">{task.name}</h4>
        <StatusBadge status={task.status} />
      </div>

      <div className="flex items-center gap-2 text-xs text-grid-muted">
        <span className={priorityColors[task.priority] || "text-gray-400"}>P{task.priority}</span>
        <span>|</span>
        <span>{Math.round(task.estimated_duration_seconds / 60)}分钟</span>
      </div>

      {task.progress > 0 && task.progress < 100 && (
        <div className="mt-2 h-1 bg-grid-border rounded-full overflow-hidden">
          <div className="h-full bg-grid-accent transition-all" style={{ width: `${task.progress}%` }} />
        </div>
      )}

      {isOnCriticalPath && (
        <div className="mt-2 text-xs text-red-400 flex items-center gap-1">
          <span>⚡</span>
          <span>关键路径</span>
        </div>
      )}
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
        <div className="animate-spin w-6 h-6 border-2 border-grid-accent border-t-transparent rounded-full" />
      </div>
    );
  }

  if (graphs.length === 0) {
    return (
      <div className="text-center py-8 text-grid-muted">
        <p>暂无任务图谱</p>
        <p className="text-sm mt-1">创建一个新的任务图谱开始</p>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      {graphs.map((graph) => (
        <motion.div
          key={graph.id}
          layout
          className={`
            p-3 rounded-lg cursor-pointer transition-all
            ${selectedId === graph.id ? "bg-grid-accent/20 ring-1 ring-grid-accent" : "bg-grid-panel hover:bg-grid-panel/80"}
          `}
          onClick={() => onSelect(graph.id)}
        >
          <div className="flex items-center justify-between">
            <h4 className="font-medium text-grid-text text-sm truncate">{graph.name}</h4>
            <button
              onClick={(e) => {
                e.stopPropagation();
                onDelete(graph.id);
              }}
              className="p-1 text-grid-muted hover:text-red-400 transition-colors"
            >
              <span>✕</span>
            </button>
          </div>
          <div className="flex items-center gap-2 mt-1 text-xs text-grid-muted">
            <span>{graph.task_count} 任务</span>
            <span>|</span>
            <span>{Math.round(graph.completion_percentage)}%</span>
            <span>|</span>
            <StatusBadge status={graph.status} />
          </div>
        </motion.div>
      ))}
    </div>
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
      // Will be handled separately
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
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
      <motion.div
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0, scale: 0.95 }}
        className="bg-grid-bg border border-grid-border rounded-xl p-6 w-full max-w-md"
      >
        <h3 className="text-lg font-display font-bold text-grid-text mb-4">创建任务图谱</h3>

        <div className="space-y-4">
          <div className="flex gap-2">
            <button
              onClick={() => setUseNaturalLanguage(false)}
              className={`flex-1 py-2 rounded-lg text-sm transition-colors ${
                !useNaturalLanguage ? "bg-grid-accent text-white" : "bg-grid-panel text-grid-muted"
              }`}
            >
              模板创建
            </button>
            <button
              onClick={() => setUseNaturalLanguage(true)}
              className={`flex-1 py-2 rounded-lg text-sm transition-colors ${
                useNaturalLanguage ? "bg-grid-accent text-white" : "bg-grid-panel text-grid-muted"
              }`}
            >
              自然语言
            </button>
          </div>

          {useNaturalLanguage ? (
            <div>
              <label className="block text-sm text-grid-muted mb-1">任务描述</label>
              <textarea
                value={nlText}
                onChange={(e) => setNlText(e.target.value)}
                placeholder="例如：对主变TR-001进行检修作业，包括绝缘检测和油样分析"
                className="w-full px-3 py-2 bg-grid-panel border border-grid-border rounded-lg text-grid-text placeholder-grid-muted focus:outline-none focus:ring-2 focus:ring-grid-accent h-24 resize-none"
              />
            </div>
          ) : (
            <>
              <div>
                <label className="block text-sm text-grid-muted mb-1">图谱名称</label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="可选，留空自动生成"
                  className="w-full px-3 py-2 bg-grid-panel border border-grid-border rounded-lg text-grid-text placeholder-grid-muted focus:outline-none focus:ring-2 focus:ring-grid-accent"
                />
              </div>

              <div>
                <label className="block text-sm text-grid-muted mb-1">任务类型</label>
                <select
                  value={taskType}
                  onChange={(e) => setTaskType(e.target.value)}
                  className="w-full px-3 py-2 bg-grid-panel border border-grid-border rounded-lg text-grid-text focus:outline-none focus:ring-2 focus:ring-grid-accent"
                >
                  {templates.map((t) => (
                    <option key={t.type} value={t.type}>
                      {t.type} ({t.subtask_count} 子任务)
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-sm text-grid-muted mb-1">设备ID (逗号分隔)</label>
                <input
                  type="text"
                  value={equipmentIds}
                  onChange={(e) => setEquipmentIds(e.target.value)}
                  placeholder="例如: TR-001, BR-002"
                  className="w-full px-3 py-2 bg-grid-panel border border-grid-border rounded-lg text-grid-text placeholder-grid-muted focus:outline-none focus:ring-2 focus:ring-grid-accent"
                />
              </div>
            </>
          )}
        </div>

        <div className="flex gap-2 mt-6">
          <button
            onClick={onClose}
            className="flex-1 py-2 rounded-lg bg-grid-panel text-grid-muted hover:bg-grid-panel/80 transition-colors"
          >
            取消
          </button>
          <button
            onClick={handleSubmit}
            className="flex-1 py-2 rounded-lg bg-grid-accent text-white hover:bg-grid-accent/80 transition-colors"
          >
            创建
          </button>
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
    if (!confirm("确定要删除这个任务图谱吗？")) return;
    try {
      await taskGraphApi.deleteGraph(id);
      if (selectedGraph?.id === id) {
        setSelectedGraph(null);
        setCriticalPath([]);
      }
      await loadData();
    } catch (err) {
      console.error("Failed to delete graph:", err);
    }
  };

  // Schedule graph
  const handleSchedule = async () => {
    if (!selectedGraph) return;
    try {
      await taskGraphApi.scheduleGraph(selectedGraph.id);
      await loadGraph(selectedGraph.id);
    } catch (err) {
      console.error("Failed to schedule graph:", err);
    }
  };

  // Group tasks by level (root vs children)
  const rootTasks = selectedGraph?.tasks.filter((t) => !t.parent_id) || [];
  const childTasks = selectedGraph?.tasks.filter((t) => t.parent_id) || [];

  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-display font-bold text-grid-text">任务图谱</h1>
          <p className="text-grid-muted text-sm mt-1">DAG任务建模与调度管理</p>
        </div>
        <button
          onClick={() => setShowCreateDialog(true)}
          className="px-4 py-2 bg-grid-accent text-white rounded-lg hover:bg-grid-accent/80 transition-colors flex items-center gap-2"
        >
          <span>+</span>
          <span>创建图谱</span>
        </button>
      </div>

      {/* Error Banner */}
      {error && (
        <div className="mb-4 p-3 bg-red-900/20 border border-red-500/50 rounded-lg text-red-400 text-sm">
          {error}
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 grid grid-cols-12 gap-6 min-h-0">
        {/* Sidebar - Graph List */}
        <div className="col-span-3 bg-grid-bg border border-grid-border rounded-xl p-4 overflow-auto">
          <h3 className="font-medium text-grid-text mb-3">任务图谱列表</h3>
          <GraphList
            graphs={graphs}
            selectedId={selectedGraph?.id || null}
            onSelect={loadGraph}
            onDelete={handleDelete}
            loading={loading}
          />
        </div>

        {/* Main - Graph Visualization */}
        <div className="col-span-9 bg-grid-bg border border-grid-border rounded-xl p-4 overflow-auto">
          {selectedGraph ? (
            <div>
              {/* Graph Header */}
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h3 className="font-medium text-grid-text">{selectedGraph.name}</h3>
                  <p className="text-xs text-grid-muted mt-1">
                    {selectedGraph.tasks.length} 任务 | {Math.round(selectedGraph.completion_percentage)}% 完成
                  </p>
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={handleSchedule}
                    className="px-3 py-1.5 bg-blue-600 text-white text-sm rounded-lg hover:bg-blue-500 transition-colors"
                  >
                    调度
                  </button>
                </div>
              </div>

              {/* Critical Path Info */}
              {criticalPath.length > 0 && (
                <div className="mb-4 p-3 bg-red-900/10 border border-red-500/30 rounded-lg">
                  <div className="flex items-center gap-2 text-red-400 text-sm">
                    <span>⚡</span>
                    <span>关键路径: {criticalPath.length} 任务</span>
                  </div>
                </div>
              )}

              {/* Root Tasks */}
              {rootTasks.length > 0 && (
                <div className="mb-4">
                  <h4 className="text-sm text-grid-muted mb-2">主任务</h4>
                  <div className="grid grid-cols-2 gap-3">
                    <AnimatePresence>
                      {rootTasks.map((task) => (
                        <TaskNodeCard
                          key={task.id}
                          task={task}
                          isOnCriticalPath={criticalPath.includes(task.id)}
                          onClick={() => {}}
                        />
                      ))}
                    </AnimatePresence>
                  </div>
                </div>
              )}

              {/* Child Tasks */}
              {childTasks.length > 0 && (
                <div>
                  <h4 className="text-sm text-grid-muted mb-2">子任务</h4>
                  <div className="grid grid-cols-3 gap-3">
                    <AnimatePresence>
                      {childTasks.map((task) => (
                        <TaskNodeCard
                          key={task.id}
                          task={task}
                          isOnCriticalPath={criticalPath.includes(task.id)}
                          onClick={() => {}}
                        />
                      ))}
                    </AnimatePresence>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-full text-grid-muted">
              <div className="text-4xl mb-4">📊</div>
              <p>选择一个任务图谱查看详情</p>
              <p className="text-sm mt-1">或创建新的任务图谱开始</p>
            </div>
          )}
        </div>
      </div>

      {/* Create Dialog */}
      <CreateGraphDialog
        isOpen={showCreateDialog}
        onClose={() => setShowCreateDialog(false)}
        onCreate={handleCreate}
        templates={templates}
      />
    </div>
  );
}

export default TaskGraph;
