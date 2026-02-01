// ============================================
// ConsistencyChecker - GMCP Model Verification (Refactored)
// ============================================
// Electric Control Room v3.0 - GMCP Platform (#00ffd0)
// Refactored to use extracted components from consistency-checker/
// ============================================

import { useState, useEffect, useMemo, useCallback, memo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  CheckCircle,
  XCircle,
  AlertTriangle,
  RefreshCw,
  FileSearch,
  Clock,
  Filter,
  Download,
  Eye,
  Wrench,
  Info,
  Zap,
  Target,
  BarChart3,
  MapPin,
  Layers,
  CircleDot,
} from "lucide-react";
import { useTranslation } from "../../hooks/useTranslation";
import { useMobile } from "../../hooks/useMobile";
import { PageHeader } from "../../components/ui/PageHeader";
import { AnimatedGrid } from "../../components/effects";

// Extracted components
import {
  type Discrepancy,
  type CheckResult,
  type CheckPhase,
  type DiscrepancyType,
  type SeverityLevel,
  containerVariants,
  itemVariants,
  SeverityBadge,
  TypeBadge,
  StatusBadge,
  AnimatedCheckmark,
  PhaseIndicator,
  AnimatedProgressBar,
  MetricCard,
  DiscrepancyCard,
  TopologyOverlay,
} from "../../components/consistency-checker";

// ============================================
// Mock Data Generators
// ============================================

function generateMockDiscrepancies(): Discrepancy[] {
  return [
    {
      id: "DISC-001",
      type: "state_mismatch",
      severity: "critical",
      description: "断路器CB-220-01状态不一致：模型显示合闸，实际为分闸状态",
      affectedEntities: ["CB-220-01", "BUS-220-A"],
      suggestedFix: "更新模型中断路器状态为分闸，或验证现场设备状态",
      detectedAt: new Date(Date.now() - 1000 * 60 * 15).toISOString(),
      status: "open",
      modelValue: "合闸 (CLOSED)",
      realValue: "分闸 (OPEN)",
    },
    {
      id: "DISC-002",
      type: "topology_mismatch",
      severity: "major",
      description: "110kV线路L-110-05拓扑连接关系与实际不符",
      affectedEntities: ["L-110-05", "SUB-EAST", "SUB-WEST"],
      suggestedFix: "检查线路两端连接点，更新拓扑模型",
      detectedAt: new Date(Date.now() - 1000 * 60 * 45).toISOString(),
      status: "acknowledged",
      modelValue: "SUB-EAST -> SUB-NORTH",
      realValue: "SUB-EAST -> SUB-WEST",
    },
    {
      id: "DISC-003",
      type: "missing_entity",
      severity: "major",
      description: "新投运电容器组CAP-35-03未在模型中注册",
      affectedEntities: ["CAP-35-03"],
      suggestedFix: "在知识图谱中添加新设备实体及其属性",
      detectedAt: new Date(Date.now() - 1000 * 60 * 120).toISOString(),
      status: "open",
    },
    {
      id: "DISC-004",
      type: "state_mismatch",
      severity: "minor",
      description: "主变T2温度测量值偏差超过阈值",
      affectedEntities: ["TRANS-T2"],
      suggestedFix: "校验温度传感器或更新模型温度参数",
      detectedAt: new Date(Date.now() - 1000 * 60 * 30).toISOString(),
      status: "open",
      modelValue: "45.2C",
      realValue: "52.8C",
    },
    {
      id: "DISC-005",
      type: "orphan_relation",
      severity: "warning",
      description: "模型中存在指向已退役设备PT-10-OLD的关联",
      affectedEntities: ["PT-10-OLD", "BUS-10-A"],
      suggestedFix: "清理知识图谱中的过期关联关系",
      detectedAt: new Date(Date.now() - 1000 * 60 * 180).toISOString(),
      status: "ignored",
    },
    {
      id: "DISC-006",
      type: "topology_mismatch",
      severity: "minor",
      description: "母线分段开关BS-110-02的连接顺序与实际接线图不符",
      affectedEntities: ["BS-110-02", "BUS-110-I", "BUS-110-II"],
      detectedAt: new Date(Date.now() - 1000 * 60 * 90).toISOString(),
      status: "open",
    },
  ];
}

function generateMockCheckResults(): CheckResult[] {
  return [
    {
      id: "CHK-001",
      timestamp: new Date().toISOString(),
      isConsistent: false,
      totalChecked: 1256,
      discrepancyCount: 6,
      confidence: 0.92,
      duration: 12.5,
      categories: {
        topology: { checked: 328, issues: 2 },
        state: { checked: 456, issues: 2 },
        entities: { checked: 312, issues: 1 },
        relations: { checked: 160, issues: 1 },
      },
    },
    {
      id: "CHK-002",
      timestamp: new Date(Date.now() - 1000 * 60 * 60 * 4).toISOString(),
      isConsistent: false,
      totalChecked: 1254,
      discrepancyCount: 4,
      confidence: 0.94,
      duration: 11.8,
      categories: {
        topology: { checked: 326, issues: 1 },
        state: { checked: 456, issues: 2 },
        entities: { checked: 312, issues: 0 },
        relations: { checked: 160, issues: 1 },
      },
    },
    {
      id: "CHK-003",
      timestamp: new Date(Date.now() - 1000 * 60 * 60 * 8).toISOString(),
      isConsistent: true,
      totalChecked: 1250,
      discrepancyCount: 0,
      confidence: 0.98,
      duration: 10.2,
      categories: {
        topology: { checked: 324, issues: 0 },
        state: { checked: 454, issues: 0 },
        entities: { checked: 312, issues: 0 },
        relations: { checked: 160, issues: 0 },
      },
    },
  ];
}

// ============================================
// Sub-Components
// ============================================

const initialCheckPhases: CheckPhase[] = [
  { id: "topology", name: "拓扑校验", status: "pending", progress: 0 },
  { id: "state", name: "状态校验", status: "pending", progress: 0 },
  { id: "entity", name: "实体校验", status: "pending", progress: 0 },
  { id: "relation", name: "关系校验", status: "pending", progress: 0 },
];

// Discrepancy Detail Panel
const DiscrepancyDetail = memo(function DiscrepancyDetail({
  discrepancy,
  onClose,
  onUpdateStatus,
}: {
  discrepancy: Discrepancy;
  onClose: () => void;
  onUpdateStatus: (id: string, status: Discrepancy["status"]) => void;
}): JSX.Element {
  return (
    <motion.div
      key="detail"
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      exit={{ opacity: 0, scale: 0.95 }}
      className="p-5 rounded-xl bg-grid-surface/50 border-l-2 border-l-[#00ffd0] border border-[#00ffd0]/20 backdrop-blur-sm"
    >
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-sm font-semibold text-grid-text">差异详情</h3>
        <button
          onClick={onClose}
          className="text-xs text-grid-muted hover:text-grid-text transition-colors"
        >
          关闭
        </button>
      </div>

      <div className="space-y-4">
        <div className="flex items-center gap-2 flex-wrap">
          <SeverityBadge severity={discrepancy.severity} />
          <TypeBadge type={discrepancy.type} />
          <StatusBadge status={discrepancy.status} />
        </div>

        <div>
          <div className="text-xs text-grid-muted mb-1">差异描述</div>
          <p className="text-sm text-grid-text leading-relaxed">{discrepancy.description}</p>
        </div>

        {(discrepancy.modelValue || discrepancy.realValue) && (
          <div className="p-3 rounded-lg bg-grid-bg/50 space-y-2">
            {discrepancy.modelValue && (
              <div className="flex items-center gap-2">
                <span className="text-xs text-grid-muted w-16">模型值:</span>
                <span className="text-sm font-mono text-orange-400">{discrepancy.modelValue}</span>
              </div>
            )}
            {discrepancy.realValue && (
              <div className="flex items-center gap-2">
                <span className="text-xs text-grid-muted w-16">实际值:</span>
                <span className="text-sm font-mono text-green-400">{discrepancy.realValue}</span>
              </div>
            )}
          </div>
        )}

        <div>
          <div className="text-xs text-grid-muted mb-2">受影响实体</div>
          <div className="flex flex-wrap gap-2">
            {discrepancy.affectedEntities.map((entity) => (
              <span
                key={entity}
                className="px-2 py-1 text-xs font-mono rounded bg-grid-surface border border-grid-border/50 text-grid-text"
              >
                {entity}
              </span>
            ))}
          </div>
        </div>

        {discrepancy.suggestedFix && (
          <div className="p-3 rounded-lg bg-green-500/10 border border-green-500/30">
            <div className="text-xs font-semibold text-green-400 mb-1 flex items-center gap-1">
              <Wrench className="w-3 h-3" />
              建议修复
            </div>
            <p className="text-xs text-green-300">{discrepancy.suggestedFix}</p>
          </div>
        )}

        <div>
          <div className="text-xs text-grid-muted mb-1">检测时间</div>
          <div className="text-sm text-grid-text">
            {new Date(discrepancy.detectedAt).toLocaleString()}
          </div>
        </div>

        {/* Actions */}
        <div className="flex flex-wrap gap-2 pt-4 border-t border-grid-border/30">
          {discrepancy.status === "open" && (
            <>
              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                onClick={() => onUpdateStatus(discrepancy.id, "acknowledged")}
                className="flex items-center gap-1 px-3 py-1.5 text-xs rounded-lg bg-yellow-500/20 text-yellow-400 border border-yellow-500/30 hover:bg-yellow-500/30"
              >
                <Eye className="w-3 h-3" />
                确认
              </motion.button>
              <motion.button
                whileHover={{ scale: 1.05, boxShadow: "0 0 15px rgba(74,222,128,0.3)" }}
                whileTap={{ scale: 0.95 }}
                onClick={() => onUpdateStatus(discrepancy.id, "resolved")}
                className="flex items-center gap-1 px-3 py-1.5 text-xs rounded-lg bg-green-500/20 text-green-400 border border-green-500/30 hover:bg-green-500/30"
              >
                <CheckCircle className="w-3 h-3" />
                标记解决
              </motion.button>
              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                onClick={() => onUpdateStatus(discrepancy.id, "ignored")}
                className="flex items-center gap-1 px-3 py-1.5 text-xs rounded-lg bg-gray-500/20 text-gray-400 border border-gray-500/30 hover:bg-gray-500/30"
              >
                忽略
              </motion.button>
            </>
          )}
          {discrepancy.status === "acknowledged" && (
            <motion.button
              whileHover={{ scale: 1.05, boxShadow: "0 0 15px rgba(74,222,128,0.3)" }}
              whileTap={{ scale: 0.95 }}
              onClick={() => onUpdateStatus(discrepancy.id, "resolved")}
              className="flex items-center gap-1 px-3 py-1.5 text-xs rounded-lg bg-green-500/20 text-green-400 border border-green-500/30 hover:bg-green-500/30"
            >
              <CheckCircle className="w-3 h-3" />
              标记解决
            </motion.button>
          )}
          {(discrepancy.status === "resolved" || discrepancy.status === "ignored") && (
            <motion.button
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              onClick={() => onUpdateStatus(discrepancy.id, "open")}
              className="flex items-center gap-1 px-3 py-1.5 text-xs rounded-lg bg-[#00ffd0]/20 text-[#00ffd0] border border-[#00ffd0]/30 hover:bg-[#00ffd0]/30"
            >
              <RefreshCw className="w-3 h-3" />
              重新打开
            </motion.button>
          )}
        </div>
      </div>
    </motion.div>
  );
});

// Check History Tab Content
const CheckHistoryTab = memo(function CheckHistoryTab({
  checkResults,
}: {
  checkResults: CheckResult[];
}): JSX.Element {
  return (
    <motion.div
      key="history"
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: 20 }}
      className="p-5 rounded-xl bg-grid-surface/50 border border-[#00ffd0]/20 backdrop-blur-sm"
    >
      <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
        <Clock className="w-4 h-4 text-[#00ffd0]" />
        校验历史记录
      </h3>
      <motion.div variants={containerVariants} initial="hidden" animate="visible" className="space-y-3">
        {checkResults.map((result, idx) => (
          <motion.div
            key={result.id}
            variants={itemVariants}
            className="p-4 rounded-xl bg-grid-bg/50 border border-grid-border/40 hover:border-[#00ffd0]/30 transition-all"
          >
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-3">
                {result.isConsistent ? (
                  <motion.div
                    initial={{ scale: 0 }}
                    animate={{ scale: 1 }}
                    transition={{ delay: idx * 0.1 }}
                  >
                    <CheckCircle className="w-5 h-5 text-green-400" />
                  </motion.div>
                ) : (
                  <XCircle className="w-5 h-5 text-red-400" />
                )}
                <span className="text-sm font-medium text-grid-text">
                  {result.isConsistent ? "校验通过" : "发现差异"}
                </span>
                <span className="text-xs text-grid-muted">
                  {result.discrepancyCount} 个问题
                </span>
              </div>
              <span className="text-xs text-grid-muted">
                {new Date(result.timestamp).toLocaleString()}
              </span>
            </div>

            <div className="grid grid-cols-4 gap-3">
              {Object.entries(result.categories).map(([key, val]) => (
                <div key={key} className="p-2 rounded bg-grid-surface/50">
                  <div className="text-xs text-grid-dim capitalize">{key}</div>
                  <div className="flex items-baseline gap-1">
                    <span className="text-sm font-mono text-grid-text">{val.checked}</span>
                    {val.issues > 0 && (
                      <span className="text-xs text-red-400">({val.issues})</span>
                    )}
                  </div>
                </div>
              ))}
            </div>

            <div className="flex items-center justify-between mt-3 pt-3 border-t border-grid-border/30 text-xs text-grid-muted">
              <span>置信度: {(result.confidence * 100).toFixed(1)}%</span>
              <span>耗时: {result.duration.toFixed(1)}s</span>
            </div>
          </motion.div>
        ))}
      </motion.div>
    </motion.div>
  );
});

// Report Tab Content
const ReportTab = memo(function ReportTab({
  discrepancies,
  summary,
  onExportJSON,
  onExportCSV,
}: {
  discrepancies: Discrepancy[];
  summary: { total: number; critical: number; major: number };
  onExportJSON: () => void;
  onExportCSV: () => void;
}): JSX.Element {
  return (
    <motion.div
      key="report"
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: 20 }}
      className="p-5 rounded-xl bg-grid-surface/50 border border-[#00ffd0]/20 backdrop-blur-sm"
    >
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
          <BarChart3 className="w-4 h-4 text-[#00ffd0]" />
          一致性分析报告
        </h3>
        <div className="flex items-center gap-2">
          <motion.button
            whileHover={{ scale: 1.05, boxShadow: "0 0 15px rgba(0,255,208,0.3)" }}
            whileTap={{ scale: 0.95 }}
            onClick={onExportJSON}
            className="flex items-center gap-1 px-3 py-1.5 text-xs rounded-lg bg-[#00ffd0]/10 text-[#00ffd0] border border-[#00ffd0]/30 hover:bg-[#00ffd0]/20"
          >
            <Download className="w-3 h-3" />
            JSON
          </motion.button>
          <motion.button
            whileHover={{ scale: 1.05, boxShadow: "0 0 15px rgba(0,255,208,0.3)" }}
            whileTap={{ scale: 0.95 }}
            onClick={onExportCSV}
            className="flex items-center gap-1 px-3 py-1.5 text-xs rounded-lg bg-[#00ffd0]/10 text-[#00ffd0] border border-[#00ffd0]/30 hover:bg-[#00ffd0]/20"
          >
            <Download className="w-3 h-3" />
            CSV
          </motion.button>
        </div>
      </div>

      <div className="space-y-4">
        {/* Distribution Chart */}
        <div className="p-4 rounded-xl bg-grid-bg/50 border border-grid-border/40">
          <h4 className="text-xs font-semibold text-grid-muted mb-3">差异分布</h4>
          <div className="space-y-3">
            {[
              { label: "状态不一致", count: discrepancies.filter((d) => d.type === "state_mismatch").length, color: "#06b6d4" },
              { label: "拓扑不一致", count: discrepancies.filter((d) => d.type === "topology_mismatch").length, color: "#a855f7" },
              { label: "缺失实体", count: discrepancies.filter((d) => d.type === "missing_entity").length, color: "#f59e0b" },
              { label: "孤立关系", count: discrepancies.filter((d) => d.type === "orphan_relation").length, color: "#10b981" },
            ].map((item) => (
              <div key={item.label} className="flex items-center gap-3">
                <span className="text-xs text-grid-muted w-20">{item.label}</span>
                <div className="flex-1 h-2 bg-grid-border/30 rounded-full overflow-hidden">
                  <motion.div
                    className="h-full rounded-full"
                    style={{ backgroundColor: item.color }}
                    initial={{ width: 0 }}
                    animate={{ width: `${(item.count / Math.max(summary.total, 1)) * 100}%` }}
                    transition={{ duration: 0.5, delay: 0.2 }}
                  />
                </div>
                <span className="text-xs font-mono text-grid-text w-8 text-right">{item.count}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Severity Distribution */}
        <div className="p-4 rounded-xl bg-grid-bg/50 border border-grid-border/40">
          <h4 className="text-xs font-semibold text-grid-muted mb-3">严重度分布</h4>
          <div className="grid grid-cols-4 gap-3">
            {[
              { label: "严重", count: summary.critical, color: "text-red-400", bg: "bg-red-500/20", border: "border-red-500/30" },
              { label: "重要", count: summary.major, color: "text-orange-400", bg: "bg-orange-500/20", border: "border-orange-500/30" },
              { label: "一般", count: discrepancies.filter((d) => d.severity === "minor").length, color: "text-yellow-400", bg: "bg-yellow-500/20", border: "border-yellow-500/30" },
              { label: "提示", count: discrepancies.filter((d) => d.severity === "warning").length, color: "text-blue-400", bg: "bg-blue-500/20", border: "border-blue-500/30" },
            ].map((item) => (
              <motion.div
                key={item.label}
                whileHover={{ scale: 1.05 }}
                className={`p-3 rounded-lg ${item.bg} border ${item.border} text-center`}
              >
                <div className={`text-2xl font-display font-bold ${item.color}`}>{item.count}</div>
                <div className="text-xs text-grid-muted mt-1">{item.label}</div>
              </motion.div>
            ))}
          </div>
        </div>

        {/* Recommendations */}
        <div className="p-4 rounded-xl bg-grid-bg/50 border border-grid-border/40">
          <h4 className="text-xs font-semibold text-grid-muted mb-3">建议措施</h4>
          <ul className="space-y-2">
            {summary.critical > 0 && (
              <motion.li
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                className="flex items-start gap-2 text-sm text-red-400"
              >
                <Zap className="w-4 h-4 mt-0.5" />
                立即处理 {summary.critical} 个严重差异，可能影响系统安全运行
              </motion.li>
            )}
            {summary.major > 0 && (
              <motion.li
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.1 }}
                className="flex items-start gap-2 text-sm text-orange-400"
              >
                <AlertTriangle className="w-4 h-4 mt-0.5" />
                尽快处理 {summary.major} 个重要差异，以确保数据准确性
              </motion.li>
            )}
            <motion.li
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.2 }}
              className="flex items-start gap-2 text-sm text-grid-muted"
            >
              <Info className="w-4 h-4 mt-0.5" />
              建议定期运行一致性校验，保持模型与实际状态同步
            </motion.li>
          </ul>
        </div>
      </div>
    </motion.div>
  );
});

// ============================================
// Main Component
// ============================================

export function ConsistencyChecker(): JSX.Element {
  const { t } = useTranslation("consistency");
  const { isMobile } = useMobile();

  // State
  const [discrepancies, setDiscrepancies] = useState<Discrepancy[]>([]);
  const [checkResults, setCheckResults] = useState<CheckResult[]>([]);
  const [selectedDiscrepancy, setSelectedDiscrepancy] = useState<Discrepancy | null>(null);
  const [expandedIds, setExpandedIds] = useState<Set<string>>(new Set());
  const [isChecking, setIsChecking] = useState(false);
  const [checkProgress, setCheckProgress] = useState(0);
  const [checkPhases, setCheckPhases] = useState<CheckPhase[]>(initialCheckPhases);
  const [activeTab, setActiveTab] = useState<"discrepancies" | "topology" | "history" | "report">("discrepancies");
  const [severityFilter, setSeverityFilter] = useState<SeverityLevel | "all">("all");
  const [typeFilter, setTypeFilter] = useState<DiscrepancyType | "all">("all");
  const [statusFilter, setStatusFilter] = useState<Discrepancy["status"] | "all">("all");
  const [selectedForBatch, setSelectedForBatch] = useState<Set<string>>(new Set());

  // Initialize data
  useEffect(() => {
    setDiscrepancies(generateMockDiscrepancies());
    setCheckResults(generateMockCheckResults());
  }, []);

  // Latest check result
  const latestResult = checkResults[0];

  // Filtered discrepancies
  const filteredDiscrepancies = useMemo(() => {
    return discrepancies.filter((d) => {
      const matchesSeverity = severityFilter === "all" || d.severity === severityFilter;
      const matchesType = typeFilter === "all" || d.type === typeFilter;
      const matchesStatus = statusFilter === "all" || d.status === statusFilter;
      return matchesSeverity && matchesType && matchesStatus;
    });
  }, [discrepancies, severityFilter, typeFilter, statusFilter]);

  // Summary statistics
  const summary = useMemo(() => ({
    total: discrepancies.length,
    critical: discrepancies.filter((d) => d.severity === "critical").length,
    major: discrepancies.filter((d) => d.severity === "major").length,
    open: discrepancies.filter((d) => d.status === "open").length,
    resolved: discrepancies.filter((d) => d.status === "resolved").length,
  }), [discrepancies]);

  // Toggle expand
  const toggleExpand = useCallback((id: string) => {
    setExpandedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  }, []);

  // Run consistency check with animated phases
  const runCheck = useCallback(() => {
    setIsChecking(true);
    setCheckProgress(0);
    setCheckPhases(initialCheckPhases.map(p => ({ ...p, status: "pending", progress: 0 })));

    const phaseIds = ["topology", "state", "entity", "relation"];
    let currentPhaseIndex = 0;

    const runPhase = (): void => {
      if (currentPhaseIndex >= phaseIds.length) {
        setIsChecking(false);
        const newResult: CheckResult = {
          id: `CHK-${String(checkResults.length + 1).padStart(3, "0")}`,
          timestamp: new Date().toISOString(),
          isConsistent: Math.random() > 0.7,
          totalChecked: 1256 + Math.floor(Math.random() * 10),
          discrepancyCount: Math.floor(Math.random() * 8),
          confidence: 0.9 + Math.random() * 0.08,
          duration: 10 + Math.random() * 5,
          categories: {
            topology: { checked: 328, issues: Math.floor(Math.random() * 3) },
            state: { checked: 456, issues: Math.floor(Math.random() * 4) },
            entities: { checked: 312, issues: Math.floor(Math.random() * 2) },
            relations: { checked: 160, issues: Math.floor(Math.random() * 2) },
          },
        };
        setCheckResults((prev) => [newResult, ...prev]);
        return;
      }

      const phaseId = phaseIds[currentPhaseIndex];

      setCheckPhases((prev) =>
        prev.map((p) =>
          p.id === phaseId ? { ...p, status: "running", progress: 0 } : p
        )
      );

      let progress = 0;
      const progressInterval = setInterval(() => {
        progress += Math.random() * 15 + 5;
        if (progress >= 100) {
          progress = 100;
          clearInterval(progressInterval);

          setCheckPhases((prev) =>
            prev.map((p) =>
              p.id === phaseId ? { ...p, status: "completed", progress: 100 } : p
            )
          );

          setCheckProgress(((currentPhaseIndex + 1) / phaseIds.length) * 100);
          currentPhaseIndex++;

          setTimeout(runPhase, 300);
        } else {
          setCheckPhases((prev) =>
            prev.map((p) => (p.id === phaseId ? { ...p, progress } : p))
          );
          setCheckProgress(
            ((currentPhaseIndex + progress / 100) / phaseIds.length) * 100
          );
        }
      }, 100);
    };

    runPhase();
  }, [checkResults.length]);

  // Update discrepancy status
  const updateStatus = useCallback((id: string, status: Discrepancy["status"]) => {
    setDiscrepancies((prev) =>
      prev.map((d) => (d.id === id ? { ...d, status } : d))
    );
    if (selectedDiscrepancy?.id === id) {
      setSelectedDiscrepancy((prev) => (prev ? { ...prev, status } : null));
    }
  }, [selectedDiscrepancy?.id]);

  // Batch status update
  const batchUpdateStatus = useCallback((status: Discrepancy["status"]) => {
    setDiscrepancies((prev) =>
      prev.map((d) => (selectedForBatch.has(d.id) ? { ...d, status } : d))
    );
    setSelectedForBatch(new Set());
  }, [selectedForBatch]);

  // Toggle batch selection
  const toggleBatchSelect = useCallback((id: string) => {
    setSelectedForBatch((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  }, []);

  // Handle topology node click
  const handleTopologyNodeClick = useCallback((entityIds: string[]) => {
    const relatedDiscrepancy = discrepancies.find((d) =>
      d.affectedEntities.some((e) => entityIds.includes(e))
    );
    if (relatedDiscrepancy) {
      setSelectedDiscrepancy(relatedDiscrepancy);
      setActiveTab("discrepancies");
    }
  }, [discrepancies]);

  // Export handlers
  const handleExportJSON = useCallback(() => {
    const report = {
      generatedAt: new Date().toISOString(),
      summary: {
        totalDiscrepancies: discrepancies.length,
        bySeverity: {
          critical: discrepancies.filter((d) => d.severity === "critical").length,
          major: discrepancies.filter((d) => d.severity === "major").length,
          minor: discrepancies.filter((d) => d.severity === "minor").length,
          warning: discrepancies.filter((d) => d.severity === "warning").length,
        },
        byStatus: {
          open: discrepancies.filter((d) => d.status === "open").length,
          acknowledged: discrepancies.filter((d) => d.status === "acknowledged").length,
          resolved: discrepancies.filter((d) => d.status === "resolved").length,
          ignored: discrepancies.filter((d) => d.status === "ignored").length,
        },
      },
      latestCheck: latestResult,
      discrepancies,
      checkHistory: checkResults,
    };

    const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `consistency-report-${new Date().toISOString().split("T")[0]}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }, [discrepancies, latestResult, checkResults]);

  const handleExportCSV = useCallback(() => {
    const headers = ["ID", "类型", "严重度", "状态", "描述", "受影响实体", "模型值", "实际值", "建议修复", "检测时间"];
    const rows = discrepancies.map((d) => [
      d.id,
      d.type,
      d.severity,
      d.status,
      `"${d.description.replace(/"/g, '""')}"`,
      `"${d.affectedEntities.join(", ")}"`,
      d.modelValue || "",
      d.realValue || "",
      d.suggestedFix ? `"${d.suggestedFix.replace(/"/g, '""')}"` : "",
      d.detectedAt,
    ]);

    const csv = [headers.join(","), ...rows.map((r) => r.join(","))].join("\n");
    const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `consistency-discrepancies-${new Date().toISOString().split("T")[0]}.csv`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }, [discrepancies]);

  return (
    <div className="relative min-h-screen p-6 space-y-6">
      {/* Background Effects */}
      <div className="fixed inset-0 pointer-events-none">
        <AnimatedGrid opacity={0.02} color="rgba(0, 255, 208, VAR)" />
        <div className="absolute inset-0 bg-gradient-to-br from-[#00ffd0]/5 via-transparent to-transparent" />
      </div>

      <div className="relative z-10">
        {/* Header */}
        <motion.div initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }}>
          <PageHeader
            icon={<FileSearch className="w-6 h-6" />}
            title={t("title")}
            subtitle={t("subtitle")}
            platform="gmcp"
            actions={
              <div className="flex items-center gap-3">
                {latestResult && (
                  <div className="flex items-center gap-2 text-xs text-grid-muted">
                    <Clock className="w-4 h-4" />
                    {t("lastCheck")}: {new Date(latestResult.timestamp).toLocaleTimeString()}
                  </div>
                )}
                <motion.button
                  onClick={runCheck}
                  disabled={isChecking}
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  className={`relative flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-all ${
                    isChecking
                      ? "bg-[#00ffd0]/20 text-[#00ffd0] cursor-not-allowed"
                      : "bg-[#00ffd0] text-grid-bg hover:bg-[#00ffd0]/90 shadow-[0_0_20px_rgba(0,255,208,0.3)]"
                  }`}
                >
                  {isChecking ? (
                    <>
                      <RefreshCw className="w-4 h-4 animate-spin" />
                      {t("checking")}
                    </>
                  ) : (
                    <>
                      <FileSearch className="w-4 h-4" />
                      {t("runCheck")}
                    </>
                  )}
                </motion.button>
              </div>
            }
          />
        </motion.div>

        {/* Check Progress */}
        <AnimatePresence>
          {isChecking && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              className="overflow-hidden"
            >
              <div className="p-5 rounded-xl bg-grid-surface/50 border border-[#00ffd0]/30 backdrop-blur-sm">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                    <RefreshCw className="w-4 h-4 text-[#00ffd0] animate-spin" />
                    一致性校验进行中...
                  </h3>
                  <PhaseIndicator phases={checkPhases} />
                </div>

                <AnimatedProgressBar
                  progress={Math.round(checkProgress)}
                  label="总体进度"
                  color="#00ffd0"
                />

                <div className="grid grid-cols-4 gap-3 mt-4">
                  {checkPhases.map((phase) => (
                    <div
                      key={phase.id}
                      className={`p-3 rounded-lg ${
                        phase.status === "completed"
                          ? "bg-green-500/10 border border-green-500/30"
                          : phase.status === "running"
                          ? "bg-[#00ffd0]/10 border border-[#00ffd0]/30"
                          : "bg-grid-bg/50 border border-grid-border/30"
                      }`}
                    >
                      <div className="flex items-center gap-2 mb-2">
                        {phase.status === "completed" ? (
                          <AnimatedCheckmark size={16} />
                        ) : phase.status === "running" ? (
                          <motion.div animate={{ rotate: 360 }} transition={{ duration: 1, repeat: Infinity, ease: "linear" }}>
                            <RefreshCw className="w-4 h-4 text-[#00ffd0]" />
                          </motion.div>
                        ) : (
                          <CircleDot className="w-4 h-4 text-grid-muted" />
                        )}
                        <span className="text-xs font-medium text-grid-text">{phase.name}</span>
                      </div>
                      <div className="h-1 bg-grid-border/30 rounded-full overflow-hidden">
                        <motion.div
                          className={`h-full rounded-full ${
                            phase.status === "completed" ? "bg-green-400" : "bg-[#00ffd0]"
                          }`}
                          initial={{ width: 0 }}
                          animate={{ width: `${phase.progress}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Summary Metrics */}
        <motion.div
          variants={containerVariants}
          initial="hidden"
          animate="visible"
          className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4"
        >
          <MetricCard
            icon={latestResult?.isConsistent ? CheckCircle : XCircle}
            label="一致性状态"
            value={latestResult?.isConsistent ? "一致" : "不一致"}
            color={latestResult?.isConsistent ? "success" : "danger"}
          />
          <MetricCard
            icon={AlertTriangle}
            label="差异总数"
            value={summary.total}
            subValue={`${summary.open} 个待处理`}
            color={summary.critical > 0 ? "danger" : summary.major > 0 ? "warning" : "success"}
          />
          <MetricCard
            icon={XCircle}
            label="严重问题"
            value={summary.critical}
            color={summary.critical > 0 ? "danger" : "success"}
          />
          <MetricCard
            icon={AlertTriangle}
            label="重要问题"
            value={summary.major}
            color={summary.major > 0 ? "warning" : "success"}
          />
          <MetricCard
            icon={Target}
            label="置信度"
            value={`${((latestResult?.confidence || 0) * 100).toFixed(1)}%`}
            color="accent"
          />
          <MetricCard
            icon={BarChart3}
            label="已检查项"
            value={latestResult?.totalChecked || 0}
            subValue={`${latestResult?.duration?.toFixed(1) || 0}s`}
            color="accent"
          />
        </motion.div>

        {/* Tab Navigation */}
        <div className={`flex items-center gap-2 p-1.5 bg-grid-surface/50 rounded-xl border border-grid-border/40 backdrop-blur-sm ${isMobile ? 'overflow-x-auto scrollbar-hide -mx-3 px-3' : ''}`}>
          {[
            { id: "discrepancies", label: isMobile ? "差异" : "差异列表", icon: AlertTriangle },
            { id: "topology", label: isMobile ? "拓扑" : "拓扑分布", icon: MapPin },
            { id: "history", label: isMobile ? "历史" : "校验历史", icon: Clock },
            { id: "report", label: isMobile ? "报告" : "分析报告", icon: BarChart3 },
          ].map((tab) => (
            <motion.button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as typeof activeTab)}
              whileTap={{ scale: 0.98 }}
              className={`flex items-center gap-1.5 ${isMobile ? 'px-3 py-1.5 text-xs' : 'px-4 py-2 text-sm'} rounded-lg font-medium transition-all flex-shrink-0 ${
                activeTab === tab.id
                  ? "bg-[#00ffd0]/20 text-[#00ffd0] border border-[#00ffd0]/30 shadow-[0_0_15px_rgba(0,255,208,0.15)]"
                  : "text-grid-muted hover:text-grid-text hover:bg-grid-panel/50"
              }`}
            >
              <tab.icon className={isMobile ? "w-3.5 h-3.5" : "w-4 h-4"} />
              {tab.label}
            </motion.button>
          ))}
        </div>

        {/* Main Content */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Panel */}
          <div className="lg:col-span-2 space-y-4">
            <AnimatePresence mode="wait">
              {activeTab === "discrepancies" && (
                <motion.div
                  key="discrepancies"
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                  className="space-y-4"
                >
                  {/* Filters */}
                  <div className="flex items-center gap-3 flex-wrap">
                    <div className="flex items-center gap-2">
                      <Filter className="w-4 h-4 text-grid-muted" />
                      <select
                        value={severityFilter}
                        onChange={(e) => setSeverityFilter(e.target.value as SeverityLevel | "all")}
                        className="px-3 py-1.5 text-sm rounded-lg bg-grid-surface border border-grid-border/50 text-grid-text focus:border-[#00ffd0]/50 focus:outline-none"
                      >
                        <option value="all">全部严重度</option>
                        <option value="critical">严重</option>
                        <option value="major">重要</option>
                        <option value="minor">一般</option>
                        <option value="warning">提示</option>
                      </select>
                    </div>
                    <select
                      value={typeFilter}
                      onChange={(e) => setTypeFilter(e.target.value as DiscrepancyType | "all")}
                      className="px-3 py-1.5 text-sm rounded-lg bg-grid-surface border border-grid-border/50 text-grid-text focus:border-[#00ffd0]/50 focus:outline-none"
                    >
                      <option value="all">全部类型</option>
                      <option value="topology_mismatch">拓扑不一致</option>
                      <option value="state_mismatch">状态不一致</option>
                      <option value="missing_entity">缺失实体</option>
                      <option value="orphan_relation">孤立关系</option>
                    </select>
                    <select
                      value={statusFilter}
                      onChange={(e) => setStatusFilter(e.target.value as Discrepancy["status"] | "all")}
                      className="px-3 py-1.5 text-sm rounded-lg bg-grid-surface border border-grid-border/50 text-grid-text focus:border-[#00ffd0]/50 focus:outline-none"
                    >
                      <option value="all">全部状态</option>
                      <option value="open">待处理</option>
                      <option value="acknowledged">已确认</option>
                      <option value="resolved">已解决</option>
                      <option value="ignored">已忽略</option>
                    </select>

                    {/* Batch Actions */}
                    {selectedForBatch.size > 0 && (
                      <motion.div
                        initial={{ opacity: 0, scale: 0.9 }}
                        animate={{ opacity: 1, scale: 1 }}
                        className="flex items-center gap-2 ml-auto"
                      >
                        <span className="text-xs text-grid-muted">
                          已选择 {selectedForBatch.size} 项
                        </span>
                        <motion.button
                          whileHover={{ scale: 1.05 }}
                          whileTap={{ scale: 0.95 }}
                          onClick={() => batchUpdateStatus("resolved")}
                          className="px-3 py-1.5 text-xs rounded-lg bg-green-500/20 text-green-400 border border-green-500/30 hover:bg-green-500/30"
                        >
                          批量解决
                        </motion.button>
                        <motion.button
                          whileHover={{ scale: 1.05 }}
                          whileTap={{ scale: 0.95 }}
                          onClick={() => batchUpdateStatus("ignored")}
                          className="px-3 py-1.5 text-xs rounded-lg bg-gray-500/20 text-gray-400 border border-gray-500/30 hover:bg-gray-500/30"
                        >
                          批量忽略
                        </motion.button>
                        <button
                          onClick={() => setSelectedForBatch(new Set())}
                          className="px-2 py-1.5 text-xs text-grid-muted hover:text-grid-text"
                        >
                          取消
                        </button>
                      </motion.div>
                    )}
                  </div>

                  {/* Discrepancy List */}
                  <motion.div variants={containerVariants} initial="hidden" animate="visible" className="space-y-3">
                    {filteredDiscrepancies.map((d) => (
                      <div key={d.id} className="flex items-start gap-2">
                        <input
                          type="checkbox"
                          checked={selectedForBatch.has(d.id)}
                          onChange={() => toggleBatchSelect(d.id)}
                          className="mt-5 w-4 h-4 rounded border-grid-border bg-grid-surface text-[#00ffd0] focus:ring-[#00ffd0]/50"
                        />
                        <div className="flex-1">
                          <DiscrepancyCard
                            discrepancy={d}
                            isSelected={selectedDiscrepancy?.id === d.id}
                            isExpanded={expandedIds.has(d.id)}
                            onClick={() => setSelectedDiscrepancy(d)}
                            onToggleExpand={() => toggleExpand(d.id)}
                          />
                        </div>
                      </div>
                    ))}

                    {filteredDiscrepancies.length === 0 && (
                      <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        className="p-12 rounded-xl bg-grid-surface/50 border border-grid-border/40 text-center"
                      >
                        <CheckCircle className="w-12 h-12 text-green-400 mx-auto mb-4" />
                        <p className="text-grid-muted">没有找到匹配的差异记录</p>
                      </motion.div>
                    )}
                  </motion.div>
                </motion.div>
              )}

              {activeTab === "topology" && (
                <motion.div
                  key="topology"
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                >
                  <TopologyOverlay
                    discrepancies={discrepancies}
                    onNodeClick={handleTopologyNodeClick}
                  />
                </motion.div>
              )}

              {activeTab === "history" && (
                <CheckHistoryTab checkResults={checkResults} />
              )}

              {activeTab === "report" && (
                <ReportTab
                  discrepancies={discrepancies}
                  summary={summary}
                  onExportJSON={handleExportJSON}
                  onExportCSV={handleExportCSV}
                />
              )}
            </AnimatePresence>
          </div>

          {/* Right Panel - Detail */}
          <div className="space-y-4">
            {/* Selected Discrepancy Detail */}
            <AnimatePresence mode="wait">
              {selectedDiscrepancy ? (
                <DiscrepancyDetail
                  discrepancy={selectedDiscrepancy}
                  onClose={() => setSelectedDiscrepancy(null)}
                  onUpdateStatus={updateStatus}
                />
              ) : (
                <motion.div
                  key="empty"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  className="p-5 rounded-xl bg-grid-surface/50 border border-grid-border/40"
                >
                  <div className="text-center py-8">
                    <Info className="w-10 h-10 text-grid-dim mx-auto mb-3" />
                    <p className="text-sm text-grid-muted">选择一个差异项查看详情</p>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            {/* Quick Stats */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 }}
              className="p-5 rounded-xl bg-grid-surface/50 border border-[#00ffd0]/20 backdrop-blur-sm"
            >
              <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                <Layers className="w-4 h-4 text-[#00ffd0]" />
                分类统计
              </h3>
              <div className="space-y-3">
                {latestResult && Object.entries(latestResult.categories).map(([key, val], idx) => (
                  <motion.div
                    key={key}
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: 0.1 * idx }}
                    className="flex items-center justify-between p-2 rounded-lg bg-grid-bg/30 hover:bg-grid-bg/50 transition-colors"
                  >
                    <span className="text-xs text-grid-muted capitalize">{key}</span>
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-mono text-grid-text">{val.checked}</span>
                      {val.issues > 0 ? (
                        <span className="text-xs text-red-400 font-mono">({val.issues})</span>
                      ) : (
                        <CheckCircle className="w-3 h-3 text-green-400" />
                      )}
                    </div>
                  </motion.div>
                ))}
              </div>
            </motion.div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default ConsistencyChecker;
