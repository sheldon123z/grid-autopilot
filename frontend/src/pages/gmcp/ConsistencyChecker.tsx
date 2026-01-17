// ============================================
// ConsistencyChecker - GMCP Model Verification
// ============================================
// Model-reality consistency validation,
// discrepancy detection and resolution
// ============================================

import { useState, useEffect, useMemo, useCallback, useRef } from "react";
import {
  CheckCircle,
  XCircle,
  AlertTriangle,
  RefreshCw,
  FileSearch,
  GitCompare,
  Activity,
  Database,
  Network,
  Clock,
  Filter,
  Download,
  Eye,
  Wrench,
  Info,
  Zap,
  Target,
  BarChart3,
  TrendingUp,
  MapPin,
} from "lucide-react";
import { useTranslation } from "../../hooks/useTranslation";
import { PageHeader } from "../../components/ui/PageHeader";

// ============================================
// Types
// ============================================

type DiscrepancyType = "topology_mismatch" | "state_mismatch" | "missing_entity" | "orphan_relation";
type SeverityLevel = "critical" | "major" | "minor" | "warning";

interface Discrepancy {
  id: string;
  type: DiscrepancyType;
  severity: SeverityLevel;
  description: string;
  affectedEntities: string[];
  suggestedFix?: string;
  detectedAt: string;
  status: "open" | "acknowledged" | "resolved" | "ignored";
  modelValue?: string;
  realValue?: string;
}

interface CheckResult {
  id: string;
  timestamp: string;
  isConsistent: boolean;
  totalChecked: number;
  discrepancyCount: number;
  confidence: number;
  duration: number;
  categories: {
    topology: { checked: number; issues: number };
    state: { checked: number; issues: number };
    entities: { checked: number; issues: number };
    relations: { checked: number; issues: number };
  };
}

// ============================================
// Mock Data Generators
// ============================================

const generateMockDiscrepancies = (): Discrepancy[] => [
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
    modelValue: "SUB-EAST → SUB-NORTH",
    realValue: "SUB-EAST → SUB-WEST",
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
    modelValue: "45.2°C",
    realValue: "52.8°C",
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

const generateMockCheckResults = (): CheckResult[] => [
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

// ============================================
// Sub-Components
// ============================================

const SeverityBadge = ({ severity }: { severity: SeverityLevel }) => {
  const config = {
    critical: { label: "严重", bg: "bg-red-500/20", border: "border-red-500/40", text: "text-red-400" },
    major: { label: "重要", bg: "bg-orange-500/20", border: "border-orange-500/40", text: "text-orange-400" },
    minor: { label: "一般", bg: "bg-yellow-500/20", border: "border-yellow-500/40", text: "text-yellow-400" },
    warning: { label: "提示", bg: "bg-blue-500/20", border: "border-blue-500/40", text: "text-blue-400" },
  };
  const c = config[severity];
  return (
    <span className={`px-2 py-0.5 text-xs font-mono font-bold rounded border ${c.bg} ${c.border} ${c.text}`}>
      {c.label}
    </span>
  );
};

const TypeBadge = ({ type }: { type: DiscrepancyType }) => {
  const config = {
    topology_mismatch: { label: "拓扑不一致", icon: Network },
    state_mismatch: { label: "状态不一致", icon: Activity },
    missing_entity: { label: "缺失实体", icon: Database },
    orphan_relation: { label: "孤立关系", icon: GitCompare },
  };
  const c = config[type];
  const Icon = c.icon;
  return (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 text-xs rounded bg-grid-surface/80 border border-grid-border/50 text-grid-muted">
      <Icon className="w-3 h-3" />
      {c.label}
    </span>
  );
};

const StatusBadge = ({ status }: { status: Discrepancy["status"] }) => {
  const config = {
    open: { label: "待处理", color: "text-red-400" },
    acknowledged: { label: "已确认", color: "text-yellow-400" },
    resolved: { label: "已解决", color: "text-green-400" },
    ignored: { label: "已忽略", color: "text-gray-400" },
  };
  const c = config[status];
  return <span className={`text-xs font-medium ${c.color}`}>{c.label}</span>;
};

const MetricCard = ({
  icon: Icon,
  label,
  value,
  subValue,
  color = "accent",
  trend,
}: {
  icon: React.ElementType;
  label: string;
  value: string | number;
  subValue?: string;
  color?: "accent" | "success" | "warning" | "danger";
  trend?: { value: number; positive: boolean };
}) => {
  const colorClasses = {
    accent: "text-grid-accent",
    success: "text-green-400",
    warning: "text-yellow-400",
    danger: "text-red-400",
  };

  return (
    <div className="metric-card-neural">
      <div className="flex items-center justify-between mb-3">
        <div className="p-2 rounded-lg bg-grid-elevated/60 border border-grid-border/40">
          <Icon className={`w-5 h-5 ${colorClasses[color]}`} />
        </div>
        {trend && (
          <div className={`flex items-center gap-1 text-xs font-mono ${trend.positive ? "text-green-400" : "text-red-400"}`}>
            <TrendingUp className={`w-3 h-3 ${!trend.positive ? "rotate-180" : ""}`} />
            {trend.value}%
          </div>
        )}
      </div>
      <div className={`text-2xl font-display font-bold ${colorClasses[color]}`}>{value}</div>
      <div className="text-xs text-grid-muted font-medium mt-1">{label}</div>
      {subValue && <div className="text-xs text-grid-dim mt-0.5">{subValue}</div>}
    </div>
  );
};

const DiscrepancyCard = ({
  discrepancy,
  isSelected,
  onClick,
}: {
  discrepancy: Discrepancy;
  isSelected: boolean;
  onClick: () => void;
}) => {
  const severityColors = {
    critical: "border-l-red-500",
    major: "border-l-orange-500",
    minor: "border-l-yellow-500",
    warning: "border-l-blue-500",
  };

  return (
    <div
      onClick={onClick}
      className={`p-4 rounded-xl border-l-4 ${severityColors[discrepancy.severity]} transition-all cursor-pointer ${
        isSelected
          ? "bg-grid-accent/10 border border-grid-accent/40"
          : "bg-grid-surface/50 border border-grid-border/40 hover:border-grid-border"
      }`}
    >
      <div className="flex items-start justify-between mb-2">
        <div className="flex items-center gap-2">
          <SeverityBadge severity={discrepancy.severity} />
          <TypeBadge type={discrepancy.type} />
        </div>
        <StatusBadge status={discrepancy.status} />
      </div>

      <p className="text-sm text-grid-text mb-2">{discrepancy.description}</p>

      <div className="flex items-center justify-between text-xs text-grid-muted">
        <span className="flex items-center gap-1">
          <Clock className="w-3 h-3" />
          {new Date(discrepancy.detectedAt).toLocaleString()}
        </span>
        <span>{discrepancy.affectedEntities.length} 个受影响实体</span>
      </div>
    </div>
  );
};

// ============================================
// Topology Overlay Visualization
// ============================================

interface TopologyNode {
  id: string;
  label: string;
  x: number;
  y: number;
  type: "substation" | "bus" | "breaker" | "transformer" | "line";
  hasIssue?: boolean;
  severity?: SeverityLevel;
}

interface TopologyEdge {
  source: string;
  target: string;
  hasIssue?: boolean;
}

const mockTopologyNodes: TopologyNode[] = [
  { id: "SUB-EAST", label: "东风变", x: 80, y: 100, type: "substation" },
  { id: "SUB-WEST", label: "西风变", x: 350, y: 100, type: "substation" },
  { id: "SUB-NORTH", label: "北风变", x: 215, y: 40, type: "substation" },
  { id: "BUS-220-A", label: "220kV-A母", x: 80, y: 180, type: "bus", hasIssue: true, severity: "critical" },
  { id: "BUS-110-I", label: "110kV-I母", x: 350, y: 180, type: "bus" },
  { id: "BUS-110-II", label: "110kV-II母", x: 420, y: 220, type: "bus", hasIssue: true, severity: "minor" },
  { id: "CB-220-01", label: "CB-01", x: 150, y: 180, type: "breaker", hasIssue: true, severity: "critical" },
  { id: "TRANS-T2", label: "T2主变", x: 215, y: 140, type: "transformer", hasIssue: true, severity: "minor" },
  { id: "BS-110-02", label: "BS-02", x: 385, y: 200, type: "breaker", hasIssue: true, severity: "minor" },
  { id: "L-110-05", label: "L-05线", x: 280, y: 70, type: "line", hasIssue: true, severity: "major" },
];

const mockTopologyEdges: TopologyEdge[] = [
  { source: "SUB-EAST", target: "BUS-220-A" },
  { source: "BUS-220-A", target: "CB-220-01" },
  { source: "CB-220-01", target: "TRANS-T2" },
  { source: "TRANS-T2", target: "SUB-NORTH" },
  { source: "SUB-NORTH", target: "L-110-05", hasIssue: true },
  { source: "L-110-05", target: "SUB-WEST", hasIssue: true },
  { source: "SUB-WEST", target: "BUS-110-I" },
  { source: "BUS-110-I", target: "BS-110-02" },
  { source: "BS-110-02", target: "BUS-110-II" },
];

const TopologyOverlay = ({
  discrepancies,
  onNodeClick,
}: {
  discrepancies: Discrepancy[];
  onNodeClick: (entityIds: string[]) => void;
}) => {
  const svgRef = useRef<SVGSVGElement>(null);
  const [hoveredNode, setHoveredNode] = useState<string | null>(null);

  const getNodeColor = (node: TopologyNode) => {
    if (!node.hasIssue) return "#3b82f6"; // blue
    switch (node.severity) {
      case "critical": return "#ef4444";
      case "major": return "#f97316";
      case "minor": return "#eab308";
      case "warning": return "#3b82f6";
      default: return "#3b82f6";
    }
  };

  const getNodeShape = (type: TopologyNode["type"]) => {
    switch (type) {
      case "substation": return { shape: "rect", w: 60, h: 30 };
      case "bus": return { shape: "rect", w: 50, h: 12 };
      case "breaker": return { shape: "circle", r: 12 };
      case "transformer": return { shape: "polygon", points: "0,-18 15,12 -15,12" };
      case "line": return { shape: "rect", w: 40, h: 10 };
      default: return { shape: "circle", r: 10 };
    }
  };

  const handleNodeClick = (node: TopologyNode) => {
    if (node.hasIssue) {
      const relatedDiscrepancies = discrepancies.filter((d) =>
        d.affectedEntities.includes(node.id)
      );
      if (relatedDiscrepancies.length > 0) {
        onNodeClick(relatedDiscrepancies[0].affectedEntities);
      }
    }
  };

  return (
    <div className="panel p-4">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
          <MapPin className="w-4 h-4 text-grid-accent" />
          拓扑差异分布
        </h3>
        <div className="flex items-center gap-4 text-xs text-grid-muted">
          <span className="flex items-center gap-1">
            <span className="w-3 h-3 rounded-full bg-red-500" /> 严重
          </span>
          <span className="flex items-center gap-1">
            <span className="w-3 h-3 rounded-full bg-orange-500" /> 重要
          </span>
          <span className="flex items-center gap-1">
            <span className="w-3 h-3 rounded-full bg-yellow-500" /> 一般
          </span>
          <span className="flex items-center gap-1">
            <span className="w-3 h-3 rounded-full bg-blue-500" /> 正常
          </span>
        </div>
      </div>

      <svg
        ref={svgRef}
        viewBox="0 0 500 260"
        className="w-full h-[220px] bg-grid-bg/30 rounded-lg"
      >
        <defs>
          <filter id="issueGlow" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="3" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
          <marker
            id="arrowConsistency"
            markerWidth="8"
            markerHeight="6"
            refX="8"
            refY="3"
            orient="auto"
          >
            <polygon points="0 0, 8 3, 0 6" fill="rgba(100, 120, 150, 0.5)" />
          </marker>
        </defs>

        {/* Edges */}
        {mockTopologyEdges.map((edge, idx) => {
          const source = mockTopologyNodes.find((n) => n.id === edge.source);
          const target = mockTopologyNodes.find((n) => n.id === edge.target);
          if (!source || !target) return null;
          return (
            <line
              key={idx}
              x1={source.x}
              y1={source.y}
              x2={target.x}
              y2={target.y}
              stroke={edge.hasIssue ? "#f97316" : "rgba(100, 120, 150, 0.4)"}
              strokeWidth={edge.hasIssue ? 2 : 1}
              strokeDasharray={edge.hasIssue ? "4 2" : "none"}
              markerEnd="url(#arrowConsistency)"
            />
          );
        })}

        {/* Nodes */}
        {mockTopologyNodes.map((node) => {
          const shape = getNodeShape(node.type);
          const color = getNodeColor(node);
          const isHovered = hoveredNode === node.id;
          const filter = node.hasIssue ? "url(#issueGlow)" : undefined;

          return (
            <g
              key={node.id}
              transform={`translate(${node.x}, ${node.y})`}
              onClick={() => handleNodeClick(node)}
              onMouseEnter={() => setHoveredNode(node.id)}
              onMouseLeave={() => setHoveredNode(null)}
              className={node.hasIssue ? "cursor-pointer" : ""}
              style={{ opacity: isHovered ? 1 : 0.9 }}
            >
              {shape.shape === "rect" && (
                <rect
                  x={-(shape.w || 40) / 2}
                  y={-(shape.h || 20) / 2}
                  width={shape.w || 40}
                  height={shape.h || 20}
                  fill={`${color}20`}
                  stroke={color}
                  strokeWidth={node.hasIssue ? 2 : 1}
                  rx={3}
                  filter={filter}
                />
              )}
              {shape.shape === "circle" && (
                <circle
                  r={shape.r || 10}
                  fill={`${color}20`}
                  stroke={color}
                  strokeWidth={node.hasIssue ? 2 : 1}
                  filter={filter}
                />
              )}
              {shape.shape === "polygon" && (
                <polygon
                  points={shape.points}
                  fill={`${color}20`}
                  stroke={color}
                  strokeWidth={node.hasIssue ? 2 : 1}
                  filter={filter}
                />
              )}
              <text
                y={node.type === "transformer" ? 28 : (shape.h || 24) / 2 + 14}
                textAnchor="middle"
                fontSize={9}
                fill="rgba(200, 210, 220, 0.9)"
                fontFamily="'JetBrains Mono', monospace"
              >
                {node.label}
              </text>
              {node.hasIssue && (
                <circle
                  cx={(shape.w || 20) / 2 - 2}
                  cy={-(shape.h || 20) / 2 + 2}
                  r={5}
                  fill={color}
                  stroke="#0a0f18"
                  strokeWidth={1}
                >
                  <animate
                    attributeName="opacity"
                    values="1;0.4;1"
                    dur="1.5s"
                    repeatCount="indefinite"
                  />
                </circle>
              )}
            </g>
          );
        })}

        {/* Hovered tooltip */}
        {hoveredNode && (() => {
          const node = mockTopologyNodes.find((n) => n.id === hoveredNode);
          if (!node || !node.hasIssue) return null;
          return (
            <g transform={`translate(${Math.min(node.x + 40, 420)}, ${Math.max(node.y - 30, 20)})`}>
              <rect
                x={0}
                y={0}
                width={80}
                height={28}
                fill="rgba(10, 15, 24, 0.95)"
                stroke="rgba(100, 120, 150, 0.5)"
                rx={4}
              />
              <text x={8} y={12} fontSize={8} fill="#9ca3af">
                {node.severity === "critical" ? "严重问题" :
                 node.severity === "major" ? "重要问题" :
                 node.severity === "minor" ? "一般问题" : "提示"}
              </text>
              <text x={8} y={22} fontSize={8} fill="#e5e7eb" fontWeight="bold">
                点击查看详情
              </text>
            </g>
          );
        })()}
      </svg>
    </div>
  );
};

// ============================================
// Main Component
// ============================================

export const ConsistencyChecker = () => {
  const { t } = useTranslation("consistency");

  // State
  const [discrepancies, setDiscrepancies] = useState<Discrepancy[]>([]);
  const [checkResults, setCheckResults] = useState<CheckResult[]>([]);
  const [selectedDiscrepancy, setSelectedDiscrepancy] = useState<Discrepancy | null>(null);
  const [isChecking, setIsChecking] = useState(false);
  const [activeTab, setActiveTab] = useState<"discrepancies" | "topology" | "history" | "report">("discrepancies");
  const [severityFilter, setSeverityFilter] = useState<SeverityLevel | "all">("all");
  const [typeFilter, setTypeFilter] = useState<DiscrepancyType | "all">("all");
  const [statusFilter, setStatusFilter] = useState<Discrepancy["status"] | "all">("all");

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

  // Run consistency check
  const runCheck = useCallback(() => {
    setIsChecking(true);
    setTimeout(() => {
      // Simulate check completion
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
      setIsChecking(false);
    }, 3000);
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

  // Handle topology node click - find and select related discrepancy
  const handleTopologyNodeClick = useCallback((entityIds: string[]) => {
    const relatedDiscrepancy = discrepancies.find((d) =>
      d.affectedEntities.some((e) => entityIds.includes(e))
    );
    if (relatedDiscrepancy) {
      setSelectedDiscrepancy(relatedDiscrepancy);
      setActiveTab("discrepancies");
    }
  }, [discrepancies]);

  // Export report as JSON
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
        byType: {
          topology_mismatch: discrepancies.filter((d) => d.type === "topology_mismatch").length,
          state_mismatch: discrepancies.filter((d) => d.type === "state_mismatch").length,
          missing_entity: discrepancies.filter((d) => d.type === "missing_entity").length,
          orphan_relation: discrepancies.filter((d) => d.type === "orphan_relation").length,
        },
      },
      latestCheck: latestResult,
      discrepancies: discrepancies.map((d) => ({
        id: d.id,
        type: d.type,
        severity: d.severity,
        status: d.status,
        description: d.description,
        affectedEntities: d.affectedEntities,
        modelValue: d.modelValue,
        realValue: d.realValue,
        suggestedFix: d.suggestedFix,
        detectedAt: d.detectedAt,
      })),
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

  // Export report as CSV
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
    const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8" }); // BOM for Excel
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
    <div className="min-h-screen p-6 space-y-6 animate-[fadeIn_0.5s_ease-out]">
      {/* Header */}
      <PageHeader
        icon={<GitCompare className="w-6 h-6" />}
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
            <button
              onClick={runCheck}
              disabled={isChecking}
              className="btn-primary flex items-center gap-2"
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
            </button>
          </div>
        }
      />

      {/* Summary Metrics */}
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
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
          icon={Activity}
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
      </div>

      {/* Tab Navigation */}
      <div className="flex items-center gap-2 p-1 bg-grid-surface/50 rounded-xl border border-grid-border/40">
        {[
          { id: "discrepancies", label: "差异列表", icon: AlertTriangle },
          { id: "topology", label: "拓扑分布", icon: MapPin },
          { id: "history", label: "校验历史", icon: Clock },
          { id: "report", label: "分析报告", icon: BarChart3 },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id as typeof activeTab)}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
              activeTab === tab.id
                ? "bg-grid-accent/20 text-grid-accent border border-grid-accent/30"
                : "text-grid-muted hover:text-grid-text hover:bg-grid-panel/50"
            }`}
          >
            <tab.icon className="w-4 h-4" />
            {tab.label}
          </button>
        ))}
      </div>

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Panel */}
        <div className="lg:col-span-2 space-y-4">
          {activeTab === "discrepancies" && (
            <>
              {/* Filters */}
              <div className="flex items-center gap-3 flex-wrap">
                <div className="flex items-center gap-2">
                  <Filter className="w-4 h-4 text-grid-muted" />
                  <select
                    value={severityFilter}
                    onChange={(e) => setSeverityFilter(e.target.value as SeverityLevel | "all")}
                    className="input-sm bg-grid-surface border-grid-border/50"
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
                  className="input-sm bg-grid-surface border-grid-border/50"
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
                  className="input-sm bg-grid-surface border-grid-border/50"
                >
                  <option value="all">全部状态</option>
                  <option value="open">待处理</option>
                  <option value="acknowledged">已确认</option>
                  <option value="resolved">已解决</option>
                  <option value="ignored">已忽略</option>
                </select>
              </div>

              {/* Discrepancy List - Grouped by Severity */}
              <div className="space-y-4">
                {severityFilter === "all" ? (
                  // Group by severity when no filter is applied
                  <>
                    {/* Critical Issues */}
                    {filteredDiscrepancies.filter((d) => d.severity === "critical").length > 0 && (
                      <div>
                        <h4 className="text-xs font-semibold text-red-400 mb-2 flex items-center gap-2">
                          <XCircle className="w-4 h-4" />
                          严重问题 ({filteredDiscrepancies.filter((d) => d.severity === "critical").length})
                        </h4>
                        <div className="space-y-3">
                          {filteredDiscrepancies
                            .filter((d) => d.severity === "critical")
                            .map((d) => (
                              <DiscrepancyCard
                                key={d.id}
                                discrepancy={d}
                                isSelected={selectedDiscrepancy?.id === d.id}
                                onClick={() => setSelectedDiscrepancy(d)}
                              />
                            ))}
                        </div>
                      </div>
                    )}

                    {/* Major Issues */}
                    {filteredDiscrepancies.filter((d) => d.severity === "major").length > 0 && (
                      <div>
                        <h4 className="text-xs font-semibold text-orange-400 mb-2 flex items-center gap-2">
                          <AlertTriangle className="w-4 h-4" />
                          重要问题 ({filteredDiscrepancies.filter((d) => d.severity === "major").length})
                        </h4>
                        <div className="space-y-3">
                          {filteredDiscrepancies
                            .filter((d) => d.severity === "major")
                            .map((d) => (
                              <DiscrepancyCard
                                key={d.id}
                                discrepancy={d}
                                isSelected={selectedDiscrepancy?.id === d.id}
                                onClick={() => setSelectedDiscrepancy(d)}
                              />
                            ))}
                        </div>
                      </div>
                    )}

                    {/* Minor Issues */}
                    {filteredDiscrepancies.filter((d) => d.severity === "minor").length > 0 && (
                      <div>
                        <h4 className="text-xs font-semibold text-yellow-400 mb-2 flex items-center gap-2">
                          <Info className="w-4 h-4" />
                          一般问题 ({filteredDiscrepancies.filter((d) => d.severity === "minor").length})
                        </h4>
                        <div className="space-y-3">
                          {filteredDiscrepancies
                            .filter((d) => d.severity === "minor")
                            .map((d) => (
                              <DiscrepancyCard
                                key={d.id}
                                discrepancy={d}
                                isSelected={selectedDiscrepancy?.id === d.id}
                                onClick={() => setSelectedDiscrepancy(d)}
                              />
                            ))}
                        </div>
                      </div>
                    )}

                    {/* Warning Issues */}
                    {filteredDiscrepancies.filter((d) => d.severity === "warning").length > 0 && (
                      <div>
                        <h4 className="text-xs font-semibold text-blue-400 mb-2 flex items-center gap-2">
                          <Info className="w-4 h-4" />
                          提示信息 ({filteredDiscrepancies.filter((d) => d.severity === "warning").length})
                        </h4>
                        <div className="space-y-3">
                          {filteredDiscrepancies
                            .filter((d) => d.severity === "warning")
                            .map((d) => (
                              <DiscrepancyCard
                                key={d.id}
                                discrepancy={d}
                                isSelected={selectedDiscrepancy?.id === d.id}
                                onClick={() => setSelectedDiscrepancy(d)}
                              />
                            ))}
                        </div>
                      </div>
                    )}
                  </>
                ) : (
                  // Show flat list when filter is applied
                  <div className="space-y-3">
                    {filteredDiscrepancies.map((d) => (
                      <DiscrepancyCard
                        key={d.id}
                        discrepancy={d}
                        isSelected={selectedDiscrepancy?.id === d.id}
                        onClick={() => setSelectedDiscrepancy(d)}
                      />
                    ))}
                  </div>
                )}

                {filteredDiscrepancies.length === 0 && (
                  <div className="panel p-12 text-center">
                    <CheckCircle className="w-12 h-12 text-green-400 mx-auto mb-4" />
                    <p className="text-grid-muted">没有找到匹配的差异记录</p>
                  </div>
                )}
              </div>
            </>
          )}

          {activeTab === "topology" && (
            <TopologyOverlay
              discrepancies={discrepancies}
              onNodeClick={handleTopologyNodeClick}
            />
          )}

          {activeTab === "history" && (
            <div className="panel p-5">
              <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                <Clock className="w-4 h-4 text-grid-accent" />
                校验历史记录
              </h3>
              <div className="space-y-3">
                {checkResults.map((result) => (
                  <div
                    key={result.id}
                    className="p-4 rounded-xl bg-grid-surface/50 border border-grid-border/40"
                  >
                    <div className="flex items-center justify-between mb-3">
                      <div className="flex items-center gap-3">
                        {result.isConsistent ? (
                          <CheckCircle className="w-5 h-5 text-green-400" />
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
                        <div key={key} className="p-2 rounded bg-grid-bg/50">
                          <div className="text-xs text-grid-dim capitalize">{key}</div>
                          <div className="flex items-baseline gap-1">
                            <span className="text-sm font-mono text-grid-text">
                              {val.checked}
                            </span>
                            {val.issues > 0 && (
                              <span className="text-xs text-red-400">
                                ({val.issues}问题)
                              </span>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>

                    <div className="flex items-center justify-between mt-3 pt-3 border-t border-grid-border/30 text-xs text-grid-muted">
                      <span>置信度: {(result.confidence * 100).toFixed(1)}%</span>
                      <span>耗时: {result.duration.toFixed(1)}s</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {activeTab === "report" && (
            <div className="panel p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                  <BarChart3 className="w-4 h-4 text-grid-accent" />
                  一致性分析报告
                </h3>
                <div className="flex items-center gap-2">
                  <button
                    onClick={handleExportJSON}
                    className="btn-sm btn-secondary flex items-center gap-1"
                    title="导出JSON格式报告"
                  >
                    <Download className="w-3 h-3" />
                    JSON
                  </button>
                  <button
                    onClick={handleExportCSV}
                    className="btn-sm btn-secondary flex items-center gap-1"
                    title="导出CSV格式（可用Excel打开）"
                  >
                    <Download className="w-3 h-3" />
                    CSV/Excel
                  </button>
                </div>
              </div>

              {/* Category Breakdown */}
              <div className="space-y-4">
                <div className="p-4 rounded-xl bg-grid-surface/50 border border-grid-border/40">
                  <h4 className="text-xs font-semibold text-grid-muted mb-3">差异分布</h4>
                  <div className="space-y-3">
                    {[
                      { label: "状态不一致", count: discrepancies.filter((d) => d.type === "state_mismatch").length, color: "bg-orange-500" },
                      { label: "拓扑不一致", count: discrepancies.filter((d) => d.type === "topology_mismatch").length, color: "bg-purple-500" },
                      { label: "缺失实体", count: discrepancies.filter((d) => d.type === "missing_entity").length, color: "bg-blue-500" },
                      { label: "孤立关系", count: discrepancies.filter((d) => d.type === "orphan_relation").length, color: "bg-cyan-500" },
                    ].map((item) => (
                      <div key={item.label} className="flex items-center gap-3">
                        <span className="text-xs text-grid-muted w-20">{item.label}</span>
                        <div className="flex-1 h-2 bg-grid-border/30 rounded-full overflow-hidden">
                          <div
                            className={`h-full ${item.color} rounded-full transition-all`}
                            style={{ width: `${(item.count / Math.max(summary.total, 1)) * 100}%` }}
                          />
                        </div>
                        <span className="text-xs font-mono text-grid-text w-8 text-right">
                          {item.count}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="p-4 rounded-xl bg-grid-surface/50 border border-grid-border/40">
                  <h4 className="text-xs font-semibold text-grid-muted mb-3">严重度分布</h4>
                  <div className="grid grid-cols-4 gap-3">
                    {[
                      { label: "严重", count: summary.critical, color: "text-red-400", bg: "bg-red-500/20" },
                      { label: "重要", count: summary.major, color: "text-orange-400", bg: "bg-orange-500/20" },
                      { label: "一般", count: discrepancies.filter((d) => d.severity === "minor").length, color: "text-yellow-400", bg: "bg-yellow-500/20" },
                      { label: "提示", count: discrepancies.filter((d) => d.severity === "warning").length, color: "text-blue-400", bg: "bg-blue-500/20" },
                    ].map((item) => (
                      <div key={item.label} className={`p-3 rounded-lg ${item.bg} text-center`}>
                        <div className={`text-2xl font-display font-bold ${item.color}`}>
                          {item.count}
                        </div>
                        <div className="text-xs text-grid-muted mt-1">{item.label}</div>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="p-4 rounded-xl bg-grid-surface/50 border border-grid-border/40">
                  <h4 className="text-xs font-semibold text-grid-muted mb-3">建议措施</h4>
                  <ul className="space-y-2">
                    {summary.critical > 0 && (
                      <li className="flex items-start gap-2 text-sm text-red-400">
                        <Zap className="w-4 h-4 mt-0.5" />
                        立即处理 {summary.critical} 个严重差异，可能影响系统安全运行
                      </li>
                    )}
                    {summary.major > 0 && (
                      <li className="flex items-start gap-2 text-sm text-orange-400">
                        <AlertTriangle className="w-4 h-4 mt-0.5" />
                        尽快处理 {summary.major} 个重要差异，以确保数据准确性
                      </li>
                    )}
                    <li className="flex items-start gap-2 text-sm text-grid-muted">
                      <Info className="w-4 h-4 mt-0.5" />
                      建议定期运行一致性校验，保持模型与实际状态同步
                    </li>
                  </ul>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Right Panel - Detail */}
        <div className="space-y-4">
          {/* Selected Discrepancy Detail */}
          {selectedDiscrepancy ? (
            <div className="panel p-5 border-l-2 border-l-grid-accent">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-semibold text-grid-text">差异详情</h3>
                <button
                  onClick={() => setSelectedDiscrepancy(null)}
                  className="text-xs text-grid-muted hover:text-grid-text"
                >
                  关闭
                </button>
              </div>

              <div className="space-y-4">
                <div className="flex items-center gap-2 flex-wrap">
                  <SeverityBadge severity={selectedDiscrepancy.severity} />
                  <TypeBadge type={selectedDiscrepancy.type} />
                  <StatusBadge status={selectedDiscrepancy.status} />
                </div>

                <div>
                  <div className="text-xs text-grid-muted mb-1">差异描述</div>
                  <p className="text-sm text-grid-text">{selectedDiscrepancy.description}</p>
                </div>

                {(selectedDiscrepancy.modelValue || selectedDiscrepancy.realValue) && (
                  <div className="p-3 rounded-lg bg-grid-surface/50 space-y-2">
                    {selectedDiscrepancy.modelValue && (
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-grid-muted w-16">模型值:</span>
                        <span className="text-sm font-mono text-orange-400">
                          {selectedDiscrepancy.modelValue}
                        </span>
                      </div>
                    )}
                    {selectedDiscrepancy.realValue && (
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-grid-muted w-16">实际值:</span>
                        <span className="text-sm font-mono text-green-400">
                          {selectedDiscrepancy.realValue}
                        </span>
                      </div>
                    )}
                  </div>
                )}

                <div>
                  <div className="text-xs text-grid-muted mb-2">受影响实体</div>
                  <div className="flex flex-wrap gap-2">
                    {selectedDiscrepancy.affectedEntities.map((entity) => (
                      <span
                        key={entity}
                        className="px-2 py-1 text-xs font-mono rounded bg-grid-surface border border-grid-border/50 text-grid-text"
                      >
                        {entity}
                      </span>
                    ))}
                  </div>
                </div>

                {selectedDiscrepancy.suggestedFix && (
                  <div className="p-3 rounded-lg bg-green-500/10 border border-green-500/30">
                    <div className="text-xs font-semibold text-green-400 mb-1 flex items-center gap-1">
                      <Wrench className="w-3 h-3" />
                      建议修复
                    </div>
                    <p className="text-xs text-green-300">{selectedDiscrepancy.suggestedFix}</p>
                  </div>
                )}

                <div>
                  <div className="text-xs text-grid-muted mb-1">检测时间</div>
                  <div className="text-sm text-grid-text">
                    {new Date(selectedDiscrepancy.detectedAt).toLocaleString()}
                  </div>
                </div>

                {/* Actions */}
                <div className="flex flex-wrap gap-2 pt-4 border-t border-grid-border/30">
                  {selectedDiscrepancy.status === "open" && (
                    <>
                      <button
                        onClick={() => updateStatus(selectedDiscrepancy.id, "acknowledged")}
                        className="btn-sm btn-secondary flex items-center gap-1"
                      >
                        <Eye className="w-3 h-3" />
                        确认
                      </button>
                      <button
                        onClick={() => updateStatus(selectedDiscrepancy.id, "resolved")}
                        className="btn-sm btn-primary flex items-center gap-1"
                      >
                        <CheckCircle className="w-3 h-3" />
                        标记解决
                      </button>
                      <button
                        onClick={() => updateStatus(selectedDiscrepancy.id, "ignored")}
                        className="btn-sm btn-ghost flex items-center gap-1"
                      >
                        忽略
                      </button>
                    </>
                  )}
                  {selectedDiscrepancy.status === "acknowledged" && (
                    <button
                      onClick={() => updateStatus(selectedDiscrepancy.id, "resolved")}
                      className="btn-sm btn-primary flex items-center gap-1"
                    >
                      <CheckCircle className="w-3 h-3" />
                      标记解决
                    </button>
                  )}
                  {(selectedDiscrepancy.status === "resolved" || selectedDiscrepancy.status === "ignored") && (
                    <button
                      onClick={() => updateStatus(selectedDiscrepancy.id, "open")}
                      className="btn-sm btn-secondary flex items-center gap-1"
                    >
                      <RefreshCw className="w-3 h-3" />
                      重新打开
                    </button>
                  )}
                </div>
              </div>
            </div>
          ) : (
            <div className="panel p-5">
              <div className="text-center py-8">
                <Info className="w-10 h-10 text-grid-dim mx-auto mb-3" />
                <p className="text-sm text-grid-muted">选择一个差异项查看详情</p>
              </div>
            </div>
          )}

          {/* Quick Stats */}
          <div className="panel p-5">
            <h3 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
              <Activity className="w-4 h-4 text-grid-accent" />
              分类统计
            </h3>
            <div className="space-y-3">
              {latestResult && Object.entries(latestResult.categories).map(([key, val]) => (
                <div key={key} className="flex items-center justify-between p-2 rounded-lg bg-grid-surface/30">
                  <span className="text-xs text-grid-muted capitalize">{key}</span>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-mono text-grid-text">{val.checked}</span>
                    {val.issues > 0 ? (
                      <span className="text-xs text-red-400">({val.issues})</span>
                    ) : (
                      <CheckCircle className="w-3 h-3 text-green-400" />
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ConsistencyChecker;
