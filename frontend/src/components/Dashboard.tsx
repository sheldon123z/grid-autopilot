import { motion } from "framer-motion";
import { Activity, AlertTriangle, CheckCircle2, Clock, Cpu, Zap } from "lucide-react";
import { useState } from "react";
import type { SystemMetrics } from "../types";
import { AgentMonitor } from "./AgentMonitor";
import { DecisionExplainer } from "./DecisionExplainer";
import { FaultPanel } from "./FaultPanel";
import { TaskQueue } from "./TaskQueue";

const mockMetrics: SystemMetrics = {
  activeAgents: 3,
  pendingTasks: 12,
  completedToday: 47,
  alertCount: 2,
  systemHealth: 98.5,
  avgResponseTime: 1.2,
  servicesOnline: 8,
  servicesTotal: 10,
};

export function Dashboard() {
  const [activeTab, setActiveTab] = useState<"tasks" | "faults" | "agents" | "decisions">("tasks");

  return (
    <div className="min-h-screen bg-grid-bg bg-circuit-pattern animate-grid-flow">
      {/* Scanline overlay */}
      <div className="fixed inset-0 pointer-events-none bg-gradient-to-b from-transparent via-grid-accent/[0.02] to-transparent animate-scan" />

      {/* Header */}
      <header className="sticky top-0 z-50 border-b border-grid-border bg-grid-surface/95 backdrop-blur-md">
        <div className="flex items-center justify-between px-6 py-4">
          <div className="flex items-center gap-4">
            <div className="relative">
              <Zap className="w-8 h-8 text-grid-accent" />
              <div className="absolute inset-0 blur-md bg-grid-accent/50 animate-pulse-slow" />
            </div>
            <div>
              <h1 className="font-display text-xl font-bold text-white tracking-tight">
                GRID AUTOPILOT
              </h1>
              <p className="font-mono text-xs text-grid-muted">
                电网自主巡航系统 v0.1.0
              </p>
            </div>
          </div>

          {/* System Status */}
          <div className="flex items-center gap-6">
            <StatusIndicator
              icon={<Cpu className="w-4 h-4" />}
              label="活跃Agent"
              value={mockMetrics.activeAgents.toString()}
              status="normal"
            />
            <StatusIndicator
              icon={<Clock className="w-4 h-4" />}
              label="待处理"
              value={mockMetrics.pendingTasks.toString()}
              status="warning"
            />
            <StatusIndicator
              icon={<CheckCircle2 className="w-4 h-4" />}
              label="今日完成"
              value={mockMetrics.completedToday.toString()}
              status="success"
            />
            <StatusIndicator
              icon={<AlertTriangle className="w-4 h-4" />}
              label="告警"
              value={mockMetrics.alertCount.toString()}
              status={mockMetrics.alertCount > 0 ? "danger" : "normal"}
            />
            <div className="h-8 w-px bg-grid-border" />
            <SystemHealthGauge health={mockMetrics.systemHealth} />
          </div>
        </div>

        {/* Tab Navigation */}
        <nav className="flex px-6 gap-1">
          {[
            { id: "tasks", label: "调度任务", icon: <Clock className="w-4 h-4" /> },
            { id: "faults", label: "故障诊断", icon: <AlertTriangle className="w-4 h-4" /> },
            { id: "agents", label: "Agent监控", icon: <Cpu className="w-4 h-4" /> },
            { id: "decisions", label: "决策解释", icon: <Activity className="w-4 h-4" /> },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as typeof activeTab)}
              className={`relative flex items-center gap-2 px-4 py-3 font-body text-sm transition-all ${
                activeTab === tab.id
                  ? "text-grid-accent"
                  : "text-grid-muted hover:text-white"
              }`}
            >
              {tab.icon}
              {tab.label}
              {activeTab === tab.id && (
                <motion.div
                  layoutId="tab-indicator"
                  className="absolute bottom-0 left-0 right-0 h-0.5 bg-grid-accent"
                  initial={false}
                />
              )}
            </button>
          ))}
        </nav>
      </header>

      {/* Main Content */}
      <main className="p-6">
        <motion.div
          key={activeTab}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.2 }}
        >
          {activeTab === "tasks" && <TaskQueue />}
          {activeTab === "faults" && <FaultPanel />}
          {activeTab === "agents" && <AgentMonitor />}
          {activeTab === "decisions" && <DecisionExplainer />}
        </motion.div>
      </main>
    </div>
  );
}

function StatusIndicator({
  icon,
  label,
  value,
  status,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
  status: "normal" | "warning" | "danger" | "success";
}) {
  const statusColors = {
    normal: "text-grid-muted",
    warning: "text-grid-warning",
    danger: "text-grid-danger",
    success: "text-grid-success",
  };

  return (
    <div className="flex items-center gap-2">
      <span className={statusColors[status]}>{icon}</span>
      <div>
        <p className="font-mono text-xs text-grid-muted">{label}</p>
        <p className={`font-display text-lg font-bold ${statusColors[status]}`}>{value}</p>
      </div>
    </div>
  );
}

function SystemHealthGauge({ health }: { health: number }) {
  const circumference = 2 * Math.PI * 18;
  const strokeDashoffset = circumference - (health / 100) * circumference;

  return (
    <div className="relative flex items-center gap-2">
      <svg width="48" height="48" className="-rotate-90">
        <circle
          cx="24"
          cy="24"
          r="18"
          fill="none"
          stroke="currentColor"
          strokeWidth="3"
          className="text-grid-border"
        />
        <circle
          cx="24"
          cy="24"
          r="18"
          fill="none"
          stroke="currentColor"
          strokeWidth="3"
          strokeDasharray={circumference}
          strokeDashoffset={strokeDashoffset}
          strokeLinecap="round"
          className="text-grid-success transition-all duration-500"
        />
      </svg>
      <div className="absolute inset-0 flex items-center justify-center">
        <span className="font-mono text-xs text-grid-success">{health}%</span>
      </div>
      <div>
        <p className="font-mono text-xs text-grid-muted">系统健康</p>
        <p className="font-display text-sm font-bold text-grid-success">正常</p>
      </div>
    </div>
  );
}
