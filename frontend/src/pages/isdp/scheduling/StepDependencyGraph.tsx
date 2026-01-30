/**
 * StepDependencyGraph - Drag-drop step ordering with dependency visualization
 */

import { useState, useRef, useMemo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  GripVertical,
  ArrowRight,
  Link2,
  Unlink,
  CheckCircle2,
  Loader2,
  AlertTriangle,
} from "lucide-react";
import type { SchedulingTask } from "../../../types";
import type { ExtendedStep } from "./types";

interface StepDependencyGraphProps {
  task: SchedulingTask;
  onStepsChange?: (steps: ExtendedStep[]) => void;
}

export function StepDependencyGraph({ task, onStepsChange }: StepDependencyGraphProps): JSX.Element {
  const [taskId, setTaskId] = useState(task.id);
  const [steps, setSteps] = useState<ExtendedStep[]>(
    task.steps && task.steps.length > 0 ? (task.steps as ExtendedStep[]) : []
  );
  const [draggedStep, setDraggedStep] = useState<string | null>(null);
  const [dragOverStep, setDragOverStep] = useState<string | null>(null);
  const [editingDependency, setEditingDependency] = useState<string | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  // Reset steps when task changes
  if (task.id !== taskId) {
    setTaskId(task.id);
    setSteps(task.steps && task.steps.length > 0 ? (task.steps as ExtendedStep[]) : []);
  }

  function getStepStatusColor(status: string): string {
    switch (status) {
      case "completed":
        return "bg-green-500/20 border-green-500/40 text-green-400";
      case "running":
        return "bg-[var(--isdp-color)]/20 border-[var(--isdp-color)]/40 text-[var(--isdp-color)]";
      case "failed":
        return "bg-red-500/20 border-red-500/40 text-red-400";
      default:
        return "bg-grid-surface/40 border-grid-border/40 text-grid-muted";
    }
  }

  function handleDragStart(e: React.DragEvent, stepId: string): void {
    setDraggedStep(stepId);
    e.dataTransfer.effectAllowed = "move";
    e.dataTransfer.setData("text/plain", stepId);
  }

  function handleDragOver(e: React.DragEvent, stepId: string): void {
    e.preventDefault();
    if (stepId !== draggedStep) {
      setDragOverStep(stepId);
    }
  }

  function handleDragLeave(): void {
    setDragOverStep(null);
  }

  function handleDrop(e: React.DragEvent, targetStepId: string): void {
    e.preventDefault();
    if (!draggedStep || draggedStep === targetStepId) {
      setDraggedStep(null);
      setDragOverStep(null);
      return;
    }

    const newSteps = [...steps];
    const draggedIndex = newSteps.findIndex((s) => s.id === draggedStep);
    const targetIndex = newSteps.findIndex((s) => s.id === targetStepId);

    if (draggedIndex === -1 || targetIndex === -1) return;

    const [removed] = newSteps.splice(draggedIndex, 1);
    newSteps.splice(targetIndex, 0, removed);

    const reorderedSteps = newSteps.map((step, idx) => ({
      ...step,
      order: idx + 1,
    }));

    setSteps(reorderedSteps);
    onStepsChange?.(reorderedSteps);
    setDraggedStep(null);
    setDragOverStep(null);
  }

  function handleDragEnd(): void {
    setDraggedStep(null);
    setDragOverStep(null);
  }

  function toggleDependency(stepId: string, dependencyId: string): void {
    const newSteps = steps.map((step) => {
      if (step.id === stepId) {
        const deps = step.dependsOn || [];
        const hasDep = deps.includes(dependencyId);
        return {
          ...step,
          dependsOn: hasDep ? deps.filter((d) => d !== dependencyId) : [...deps, dependencyId],
        };
      }
      return step;
    });
    setSteps(newSteps);
    onStepsChange?.(newSteps);
    setEditingDependency(null);
  }

  const dependencyPaths = useMemo(() => {
    const paths: { from: string; to: string; path: string }[] = [];

    steps.forEach((step) => {
      if (step.dependsOn && step.dependsOn.length > 0) {
        step.dependsOn.forEach((depId) => {
          const fromIndex = steps.findIndex((s) => s.id === depId);
          const toIndex = steps.findIndex((s) => s.id === step.id);

          if (fromIndex !== -1 && toIndex !== -1) {
            const startY = fromIndex * 56 + 28;
            const endY = toIndex * 56 + 28;
            const startX = 24;
            const endX = 24;
            const midX = -10;

            paths.push({
              from: depId,
              to: step.id,
              path: `M ${startX} ${startY} C ${midX} ${startY}, ${midX} ${endY}, ${endX} ${endY}`,
            });
          }
        });
      }
    });

    return paths;
  }, [steps]);

  if (!steps || steps.length === 0) {
    return (
      <div className="text-center py-8 text-grid-dim text-sm">
        <div className="text-2xl mb-2">📋</div>
        无步骤数据
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {/* Header with actions */}
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2 text-xs text-grid-muted">
          <GripVertical className="w-3 h-3" />
          <span className="font-mono">拖拽调整顺序</span>
        </div>
        <div className="flex items-center gap-1 text-xs text-grid-dim font-mono">
          <span>{steps.length} 步骤</span>
        </div>
      </div>

      {/* Steps list with dependency visualization */}
      <div ref={containerRef} className="relative">
        {/* Dependency arrows SVG overlay */}
        <svg className="absolute left-0 top-0 w-8 h-full pointer-events-none overflow-visible" style={{ zIndex: 0 }}>
          {dependencyPaths.map((dep, idx) => (
            <g key={idx}>
              <motion.path
                d={dep.path}
                fill="none"
                stroke="rgba(167, 139, 250, 0.4)"
                strokeWidth="2"
                strokeDasharray="4 2"
                initial={{ pathLength: 0 }}
                animate={{ pathLength: 1 }}
                transition={{ duration: 0.5 }}
              />
              <motion.circle
                cx="24"
                cy={steps.findIndex((s) => s.id === dep.to) * 56 + 28}
                r="3"
                fill="rgba(167, 139, 250, 0.6)"
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                transition={{ delay: 0.3 }}
              />
            </g>
          ))}
        </svg>

        {/* Steps list */}
        <div className="space-y-2 pl-8">
          {steps.map((step, idx) => (
            <motion.div
              key={step.id}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: idx * 0.05 }}
              draggable
              onDragStart={(e) => handleDragStart(e as unknown as React.DragEvent, step.id)}
              onDragOver={(e) => handleDragOver(e as unknown as React.DragEvent, step.id)}
              onDragLeave={handleDragLeave}
              onDrop={(e) => handleDrop(e as unknown as React.DragEvent, step.id)}
              onDragEnd={handleDragEnd}
              className={`group flex items-center gap-3 p-3 rounded-lg border transition-all cursor-move ${getStepStatusColor(step.status)} ${
                draggedStep === step.id ? "opacity-50 scale-95" : ""
              } ${dragOverStep === step.id ? "ring-2 ring-[var(--isdp-color)] ring-offset-1 ring-offset-grid-bg" : ""}`}
            >
              {/* Drag handle */}
              <div className="flex-shrink-0 text-grid-dim group-hover:text-grid-muted transition-colors">
                <GripVertical className="w-4 h-4" />
              </div>

              {/* Order number */}
              <div className="flex-shrink-0 w-6 h-6 rounded-full bg-grid-surface/60 border border-grid-border/40 flex items-center justify-center text-xs font-mono font-bold">
                {step.order}
              </div>

              {/* Step info */}
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-medium text-grid-text truncate">{step.action}</span>
                  <span className="text-xs px-1.5 py-0.5 rounded bg-grid-surface/60 text-grid-dim font-mono">
                    {step.target}
                  </span>
                </div>
                {step.duration && (
                  <div className="text-2xs text-grid-dim mt-0.5 font-mono">预计 {step.duration} 分钟</div>
                )}
              </div>

              {/* Dependency indicator */}
              <div className="flex-shrink-0 flex items-center gap-1">
                {step.dependsOn && step.dependsOn.length > 0 && (
                  <span className="text-2xs px-1.5 py-0.5 rounded-full bg-[var(--isdp-color)]/10 text-[var(--isdp-color)] border border-[var(--isdp-color)]/20">
                    {step.dependsOn.length} 前置
                  </span>
                )}

                {/* Edit dependency button */}
                <motion.button
                  whileHover={{ scale: 1.1 }}
                  whileTap={{ scale: 0.9 }}
                  onClick={() => setEditingDependency(editingDependency === step.id ? null : step.id)}
                  className={`p-1 rounded transition-colors ${
                    editingDependency === step.id
                      ? "bg-[var(--isdp-color)]/20 text-[var(--isdp-color)]"
                      : "text-grid-dim hover:text-grid-muted hover:bg-grid-surface/60"
                  }`}
                  title="编辑依赖"
                >
                  <Link2 className="w-3 h-3" />
                </motion.button>
              </div>

              {/* Status indicator */}
              <div className="flex-shrink-0">
                {step.status === "completed" && <CheckCircle2 className="w-4 h-4 text-green-400" />}
                {step.status === "running" && <Loader2 className="w-4 h-4 text-[var(--isdp-color)] animate-spin" />}
                {step.status === "failed" && <AlertTriangle className="w-4 h-4 text-red-400" />}
              </div>
            </motion.div>
          ))}
        </div>

        {/* Dependency editor dropdown */}
        <AnimatePresence>
          {editingDependency && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              className="mt-2 p-3 rounded-lg bg-grid-panel border border-grid-border/40"
            >
              <div className="text-xs text-grid-muted mb-2 flex items-center gap-2">
                <Link2 className="w-3 h-3" />
                选择前置步骤依赖
              </div>
              <div className="space-y-1">
                {steps
                  .filter(
                    (s) =>
                      s.id !== editingDependency &&
                      s.order < (steps.find((st) => st.id === editingDependency)?.order || 999)
                  )
                  .map((depStep) => {
                    const currentStep = steps.find((s) => s.id === editingDependency);
                    const hasDep = currentStep?.dependsOn?.includes(depStep.id);
                    return (
                      <motion.button
                        key={depStep.id}
                        whileHover={{ scale: 1.01 }}
                        whileTap={{ scale: 0.99 }}
                        onClick={() => toggleDependency(editingDependency, depStep.id)}
                        className={`w-full flex items-center justify-between p-2 rounded text-xs transition-colors ${
                          hasDep
                            ? "bg-[var(--isdp-color)]/10 border border-[var(--isdp-color)]/30 text-[var(--isdp-color)]"
                            : "bg-grid-surface/40 border border-grid-border/30 text-grid-muted hover:border-grid-border/60"
                        }`}
                      >
                        <span className="flex items-center gap-2">
                          <span className="font-mono">{depStep.order}.</span>
                          <span>{depStep.action}</span>
                          <span className="text-grid-dim">({depStep.target})</span>
                        </span>
                        {hasDep ? <Unlink className="w-3 h-3" /> : <ArrowRight className="w-3 h-3" />}
                      </motion.button>
                    );
                  })}
              </div>
              {steps.filter(
                (s) =>
                  s.id !== editingDependency &&
                  s.order < (steps.find((st) => st.id === editingDependency)?.order || 999)
              ).length === 0 && <div className="text-xs text-grid-dim text-center py-2">首个步骤无可选前置依赖</div>}
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Timeline preview */}
      <div className="pt-3 border-t border-grid-border/30">
        <div className="text-xs text-grid-muted mb-2 font-mono">步骤时间线预览</div>
        <div className="flex items-center gap-1 overflow-x-auto pb-1">
          {steps.map((step, idx) => (
            <div key={step.id} className="flex items-center">
              <motion.div
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                transition={{ delay: idx * 0.05 }}
                className={`flex-shrink-0 h-6 rounded flex items-center justify-center text-2xs font-medium px-2 ${getStepStatusColor(step.status)}`}
                style={{
                  minWidth: step.duration ? `${Math.max(step.duration / 10, 24)}px` : "24px",
                }}
                title={`${step.action} (${step.duration || "?"}min)`}
              >
                {step.order}
              </motion.div>
              {idx < steps.length - 1 && <ArrowRight className="w-3 h-3 text-grid-dim mx-0.5 flex-shrink-0" />}
            </div>
          ))}
        </div>
        <div className="text-2xs text-grid-dim mt-1 font-mono">
          总预计时长: {steps.reduce((acc, s) => acc + (s.duration || 0), 0)} 分钟
        </div>
      </div>
    </div>
  );
}
