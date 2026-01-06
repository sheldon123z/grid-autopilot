import { useEffect, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Loader2,
  MapPin,
  RefreshCw,
  Target,
  Wifi,
  WifiOff,
  Zap,
} from "lucide-react";
import type { FaultDiagnosisView, RiskLevel, FaultStatus } from "../types/fault";
import {
  useFaultStore,
  selectIsDiagnosisInProgress,
} from "../stores/faultStore";

// ============================================
// FaultPanel Component
// ============================================

export function FaultPanel() {
  const {
    faultViews,
    activeCount,
    resolvedCount,
    isLoadingAlarms,
    wsConnected,
    error,
    fetchAggregatedAlarms,
    connectWebSocket,
    disconnectWebSocket,
    clearError,
  } = useFaultStore();

  // Fetch alarms on mount
  useEffect(() => {
    fetchAggregatedAlarms();
  }, [fetchAggregatedAlarms]);

  // Connect WebSocket on mount
  useEffect(() => {
    connectWebSocket().catch((err) => {
      console.error("Failed to connect WebSocket:", err);
    });

    return () => {
      disconnectWebSocket();
    };
  }, [connectWebSocket, disconnectWebSocket]);

  // Refresh handler
  const handleRefresh = useCallback(() => {
    clearError();
    fetchAggregatedAlarms();
  }, [clearError, fetchAggregatedAlarms]);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h2 className="font-display text-lg font-bold text-white">
          Fault Diagnosis Panel
        </h2>
        <div className="flex items-center gap-4">
          {/* Connection Status */}
          <ConnectionStatus connected={wsConnected} />

          {/* Refresh Button */}
          <button
            onClick={handleRefresh}
            disabled={isLoadingAlarms}
            className="p-2 rounded-lg bg-grid-panel/50 text-grid-muted hover:text-white hover:bg-grid-panel transition-colors disabled:opacity-50"
            title="Refresh alarms"
          >
            <RefreshCw
              className={`w-4 h-4 ${isLoadingAlarms ? "animate-spin" : ""}`}
            />
          </button>

          {/* Status Badges */}
          <StatusBadge status="active" count={activeCount} />
          <StatusBadge status="resolved" count={resolvedCount} />
        </div>
      </div>

      {/* Error Message */}
      <AnimatePresence>
        {error && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="p-4 rounded-lg bg-grid-danger/20 border border-grid-danger/50 text-grid-danger"
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <AlertTriangle className="w-4 h-4" />
                <span className="font-body text-sm">{error}</span>
              </div>
              <button
                onClick={clearError}
                className="text-grid-muted hover:text-white transition-colors"
              >
                x
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Loading State */}
      {isLoadingAlarms && faultViews.length === 0 && (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="w-8 h-8 text-grid-accent animate-spin" />
          <span className="ml-3 font-body text-grid-muted">
            Loading fault data...
          </span>
        </div>
      )}

      {/* Empty State */}
      {!isLoadingAlarms && faultViews.length === 0 && (
        <div className="flex flex-col items-center justify-center py-12 text-center">
          <CheckCircle2 className="w-12 h-12 text-grid-success mb-4" />
          <h3 className="font-display text-lg font-bold text-white mb-2">
            No Active Faults
          </h3>
          <p className="font-body text-sm text-grid-muted max-w-md">
            The system is operating normally. Real-time alarms will appear here
            when detected.
          </p>
        </div>
      )}

      {/* Fault Cards Grid */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <AnimatePresence mode="popLayout">
          {faultViews.map((fault, index) => (
            <motion.div
              key={fault.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95 }}
              transition={{ delay: index * 0.1 }}
              layout
            >
              <FaultCard fault={fault} />
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
    </div>
  );
}

// ============================================
// Connection Status Component
// ============================================

function ConnectionStatus({ connected }: { connected: boolean }) {
  return (
    <div
      className={`flex items-center gap-2 px-3 py-1.5 rounded-lg border ${
        connected
          ? "bg-grid-success/20 text-grid-success border-grid-success/50"
          : "bg-grid-danger/20 text-grid-danger border-grid-danger/50"
      }`}
    >
      {connected ? (
        <Wifi className="w-4 h-4" />
      ) : (
        <WifiOff className="w-4 h-4" />
      )}
      <span className="font-mono text-xs">
        {connected ? "Live" : "Offline"}
      </span>
    </div>
  );
}

// ============================================
// Status Badge Component
// ============================================

function StatusBadge({
  status,
  count,
}: {
  status: "active" | "resolved";
  count: number;
}) {
  const styles = {
    active: "bg-grid-danger/20 text-grid-danger border-grid-danger/50",
    resolved: "bg-grid-success/20 text-grid-success border-grid-success/50",
  };

  return (
    <div
      className={`flex items-center gap-2 px-3 py-1.5 rounded-lg border ${styles[status]}`}
    >
      {status === "active" ? (
        <AlertTriangle className="w-4 h-4" />
      ) : (
        <CheckCircle2 className="w-4 h-4" />
      )}
      <span className="font-mono text-sm">{count}</span>
      <span className="font-body text-xs">
        {status === "active" ? "Active Faults" : "Resolved"}
      </span>
    </div>
  );
}

// ============================================
// Fault Card Component
// ============================================

function FaultCard({ fault }: { fault: FaultDiagnosisView }) {
  const { executeDiagnosis, selectFault } = useFaultStore();
  const isDiagnosisInProgress = useFaultStore((state) =>
    selectIsDiagnosisInProgress(state, fault.id)
  );

  const severityStyles: Record<
    RiskLevel,
    { border: string; bg: string; text: string }
  > = {
    low: {
      border: "border-grid-success",
      bg: "bg-grid-success/10",
      text: "text-grid-success",
    },
    medium: {
      border: "border-grid-warning",
      bg: "bg-grid-warning/10",
      text: "text-grid-warning",
    },
    high: {
      border: "border-grid-danger",
      bg: "bg-grid-danger/10",
      text: "text-grid-danger",
    },
    critical: {
      border: "border-red-500",
      bg: "bg-red-500/10",
      text: "text-red-400",
    },
  };

  const style = severityStyles[fault.severity];

  const statusConfig: Record<
    FaultStatus,
    { label: string; labelZh: string; color: string }
  > = {
    detected: { label: "Detected", labelZh: "Detected", color: "text-grid-accent" },
    analyzing: {
      label: "Analyzing",
      labelZh: "Analyzing",
      color: "text-grid-warning",
    },
    diagnosed: {
      label: "Diagnosed",
      labelZh: "Diagnosed",
      color: "text-grid-success",
    },
    resolved: {
      label: "Resolved",
      labelZh: "Resolved",
      color: "text-grid-muted",
    },
  };

  const handleExecuteDiagnosis = async () => {
    if (isDiagnosisInProgress) return;
    await executeDiagnosis(fault.id);
  };

  const handleViewDetails = () => {
    selectFault(fault.id);
  };

  return (
    <div
      className={`rounded-lg border-l-4 ${style.border} bg-grid-surface overflow-hidden`}
    >
      {/* Header */}
      <div className={`p-4 ${style.bg}`}>
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            <div className={`p-2 rounded-lg ${style.bg}`}>
              <Zap className={`w-5 h-5 ${style.text}`} />
            </div>
            <div>
              <h3 className="font-display font-bold text-white">
                {fault.faultType}
              </h3>
              <div className="flex items-center gap-2 mt-1">
                <MapPin className="w-3 h-3 text-grid-muted" />
                <span className="font-mono text-xs text-grid-muted">
                  {fault.location}
                </span>
              </div>
            </div>
          </div>
          <div className="text-right">
            <span
              className={`font-mono text-sm ${statusConfig[fault.status].color}`}
            >
              {statusConfig[fault.status].label}
            </span>
            <div className="flex items-center gap-1 mt-1">
              <Clock className="w-3 h-3 text-grid-muted" />
              <span className="font-mono text-xs text-grid-muted">
                {formatTime(fault.detectedAt)}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="p-4 space-y-4">
        {/* Root Cause */}
        <div>
          <div className="flex items-center gap-2 mb-2">
            <Target className="w-4 h-4 text-grid-accent" />
            <span className="font-mono text-xs text-grid-muted">
              Root Cause Analysis
            </span>
            <span className="ml-auto font-mono text-xs text-grid-accent">
              Confidence {(fault.confidence * 100).toFixed(0)}%
            </span>
          </div>
          <p className="font-body text-sm text-white bg-grid-panel/50 rounded p-3">
            {fault.rootCause}
          </p>
        </div>

        {/* Affected Area */}
        {fault.affectedArea.length > 0 && (
          <div>
            <p className="font-mono text-xs text-grid-muted mb-2">
              Affected Area
            </p>
            <div className="flex flex-wrap gap-2">
              {fault.affectedArea.slice(0, 5).map((area) => (
                <span
                  key={area}
                  className="px-2 py-1 rounded bg-grid-panel border border-grid-border font-mono text-xs text-white"
                >
                  {area}
                </span>
              ))}
              {fault.affectedArea.length > 5 && (
                <span className="px-2 py-1 rounded bg-grid-panel border border-grid-border font-mono text-xs text-grid-muted">
                  +{fault.affectedArea.length - 5} more
                </span>
              )}
            </div>
          </div>
        )}

        {/* Suggested Actions */}
        {fault.suggestedActions.length > 0 && (
          <div>
            <p className="font-mono text-xs text-grid-muted mb-2">
              Recommended Actions
            </p>
            <div className="space-y-2">
              {fault.suggestedActions.slice(0, 3).map((action, index) => (
                <div
                  key={index}
                  className="flex items-center gap-3 p-2 rounded bg-grid-panel/30 border border-grid-border/50"
                >
                  <span className="flex items-center justify-center w-5 h-5 rounded-full bg-grid-accent/20 font-mono text-xs text-grid-accent">
                    {index + 1}
                  </span>
                  <span className="font-body text-sm text-white">{action}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Action Buttons */}
        <div className="flex gap-3 pt-2">
          <button
            onClick={handleViewDetails}
            className="flex-1 py-2 rounded-lg bg-grid-accent/20 text-grid-accent font-body text-sm hover:bg-grid-accent/30 transition-colors border border-grid-accent/50"
          >
            View Details
          </button>
          <button
            onClick={handleExecuteDiagnosis}
            disabled={isDiagnosisInProgress || fault.status === "resolved"}
            className="flex-1 py-2 rounded-lg bg-grid-success/20 text-grid-success font-body text-sm hover:bg-grid-success/30 transition-colors border border-grid-success/50 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
          >
            {isDiagnosisInProgress ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Diagnosing...</span>
              </>
            ) : (
              <span>Execute Diagnosis</span>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}

// ============================================
// Helper Functions
// ============================================

function formatTime(isoString: string): string {
  try {
    const date = new Date(isoString);
    return date.toLocaleTimeString("en-US", {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    });
  } catch {
    return isoString;
  }
}
