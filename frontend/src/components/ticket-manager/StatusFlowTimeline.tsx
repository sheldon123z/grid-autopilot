/**
 * StatusFlowTimeline Component
 * Visual timeline showing ticket status progression
 */

import { memo } from "react";
import { motion } from "framer-motion";
import { Edit3, Clock, CheckCircle, XCircle, FileCheck } from "lucide-react";
import type { TicketStatus } from "./types";

interface StatusFlowTimelineProps {
  currentStatus: TicketStatus;
}

const statusFlow = [
  { status: "draft", label: "草稿", icon: Edit3 },
  { status: "pending", label: "待审批", icon: Clock },
  { status: "approved", label: "已批准", icon: CheckCircle },
  { status: "completed", label: "已完成", icon: FileCheck },
] as const;

function getStatusIndex(status: TicketStatus): number {
  if (status === "rejected") return 2;
  if (status === "cancelled") return 0;
  return statusFlow.findIndex((s) => s.status === status);
}

export const StatusFlowTimeline = memo(function StatusFlowTimeline({
  currentStatus,
}: StatusFlowTimelineProps) {
  const currentIndex = getStatusIndex(currentStatus);
  const isRejected = currentStatus === "rejected";

  return (
    <div className="relative">
      <div className="flex items-center justify-between">
        {statusFlow.map((step, idx) => {
          const Icon = isRejected && idx === 2 ? XCircle : step.icon;
          const isCompleted = idx < currentIndex;
          const isCurrent = idx === currentIndex;

          return (
            <div key={step.status} className="flex flex-col items-center relative z-10">
              <motion.div
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                transition={{ delay: idx * 0.1 }}
                className={`w-8 h-8 rounded-full flex items-center justify-center transition-all ${
                  isCompleted
                    ? "bg-purple-500/20 border border-purple-500/60"
                    : isCurrent
                      ? isRejected && idx === 2
                        ? "bg-red-500/20 border border-red-500/60"
                        : "bg-purple-500/30 border-2 border-purple-500 shadow-[0_0_15px_rgba(167,139,250,0.4)]"
                      : "bg-grid-surface border border-grid-border/50"
                }`}
              >
                <Icon
                  className={`w-4 h-4 ${
                    isCompleted
                      ? "text-purple-400"
                      : isCurrent
                        ? isRejected && idx === 2
                          ? "text-red-400"
                          : "text-purple-400"
                        : "text-grid-dim"
                  }`}
                />
              </motion.div>
              <span
                className={`text-xs mt-1 ${
                  isCurrent
                    ? isRejected
                      ? "text-red-400"
                      : "text-purple-400 font-medium"
                    : isCompleted
                      ? "text-purple-400/70"
                      : "text-grid-dim"
                }`}
              >
                {isRejected && idx === 2 ? "已驳回" : step.label}
              </span>
            </div>
          );
        })}
      </div>
      {/* Progress line */}
      <div className="absolute top-4 left-4 right-4 h-px bg-grid-border/30" style={{ transform: "translateY(-50%)" }}>
        <motion.div
          className="h-full bg-purple-500/60"
          initial={{ width: 0 }}
          animate={{ width: `${(currentIndex / (statusFlow.length - 1)) * 100}%` }}
          transition={{ duration: 0.5, ease: "easeOut" }}
        />
      </div>
    </div>
  );
});
