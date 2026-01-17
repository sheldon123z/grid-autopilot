import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Clock,
  ClipboardList,
  FileSearch,
  Flame,
  MapPin,
  RefreshCw,
  Search,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import { useFaultStore } from "../../stores";
import { useLocale } from "../../hooks/useLocale";
import { PageHeader } from "../../components/ui/PageHeader";
import { StatCard, StatGrid } from "../../components/ui/StatCard";
import { FilterBar } from "../../components/ui/FilterBar";
import type { FaultDiagnosisView, FaultStatus, RiskLevel } from "../../types/fault";

const severityStyles: Record<
  RiskLevel,
  { labelKey: string; badge: string; ring: string; icon: typeof Flame }
> = {
  low: {
    labelKey: "situationAwareness.low",
    badge: "bg-grid-info/20 text-grid-info border-grid-info/30",
    ring: "ring-grid-info/30",
    icon: ShieldCheck,
  },
  medium: {
    labelKey: "situationAwareness.medium",
    badge: "bg-grid-warning/20 text-grid-warning border-grid-warning/30",
    ring: "ring-grid-warning/30",
    icon: AlertTriangle,
  },
  high: {
    labelKey: "situationAwareness.high",
    badge: "bg-orange-500/20 text-orange-400 border-orange-500/30",
    ring: "ring-orange-500/30",
    icon: Flame,
  },
  critical: {
    labelKey: "situationAwareness.critical",
    badge: "bg-grid-danger/20 text-grid-danger border-grid-danger/30",
    ring: "ring-grid-danger/30",
    icon: AlertTriangle,
  },
};

const statusLabelKeys: Record<FaultStatus, string> = {
  detected: "diagnosisPanel.detected",
  analyzing: "diagnosisPanel.analyzing",
  diagnosed: "diagnosisPanel.diagnosed",
  resolved: "diagnosisPanel.resolved",
};

const mockFaults: FaultDiagnosisView[] = [
  {
    id: "FD-2024-118",
    faultType: "Transformer differential trip",
    location: "Substation A / Transformer T2",
    severity: "critical",
    detectedAt: new Date(Date.now() - 1000 * 60 * 12).toISOString(),
    affectedArea: ["BUS-110-A", "TRANS-T2", "LINE-110-4"],
    rootCause: "Oil temperature spike triggered differential protection.",
    confidence: 0.93,
    suggestedActions: [
      "Isolate Transformer T2",
      "Verify cooling system telemetry",
      "Prepare standby transformer",
    ],
    status: "diagnosed",
    diagnosticChain: [
      {
        step: 1,
        analysis: "Matched protection relay signatures",
        evidence: ["Relay 87T operated", "T2 temperature 96C"],
        confidence: 0.91,
        timestamp: new Date(Date.now() - 1000 * 60 * 11).toISOString(),
      },
      {
        step: 2,
        analysis: "Excluded external fault based on line currents",
        evidence: ["Line currents stable", "No bus fault alarms"],
        confidence: 0.87,
        timestamp: new Date(Date.now() - 1000 * 60 * 10).toISOString(),
      },
    ],
  },
  {
    id: "FD-2024-119",
    faultType: "Line overload",
    location: "Line L-220-07",
    severity: "high",
    detectedAt: new Date(Date.now() - 1000 * 60 * 35).toISOString(),
    affectedArea: ["LINE-220-07", "BUS-220-B"],
    rootCause: "Sustained overload above 120% for 8 minutes.",
    confidence: 0.79,
    suggestedActions: ["Reduce corridor transfer", "Re-dispatch feeder loads"],
    status: "analyzing",
  },
  {
    id: "FD-2024-120",
    faultType: "Breaker misoperation",
    location: "Breaker CB-35-02",
    severity: "medium",
    detectedAt: new Date(Date.now() - 1000 * 60 * 90).toISOString(),
    affectedArea: ["CB-35-02", "BUS-35-A"],
    rootCause: "Trip coil current spike without fault current.",
    confidence: 0.68,
    suggestedActions: ["Inspect breaker mechanism", "Run insulation test"],
    status: "detected",
  },
];

function formatTime(value: string) {
  return new Date(value).toLocaleString();
}

function TopologyOverlay({ fault, t }: { fault: FaultDiagnosisView | null; t: (key: string) => string }) {
  const nodes = [
    { id: "BUS-110-A", x: 40, y: 40 },
    { id: "BUS-110-B", x: 140, y: 40 },
    { id: "TRANS-T2", x: 90, y: 95 },
    { id: "LINE-110-4", x: 40, y: 150 },
    { id: "CB-35-02", x: 140, y: 150 },
  ];

  const highlight = new Set(
    fault?.affectedArea?.length ? fault.affectedArea : fault?.location ? [fault.location] : []
  );

  return (
    <div className="panel-inset p-4">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-grid-text">
          <MapPin className="w-4 h-4 text-grid-accent" />
          {t('diagnosisPanel.locationOverlay')}
        </div>
        <span className="text-xs text-grid-muted">{t('diagnosisPanel.simplifiedTopology')}</span>
      </div>
      <svg viewBox="0 0 180 190" className="w-full h-44 rounded-lg bg-grid-bg/60 border border-grid-border">
        <line x1="40" y1="40" x2="90" y2="95" stroke="#334155" strokeWidth="2" />
        <line x1="140" y1="40" x2="90" y2="95" stroke="#334155" strokeWidth="2" />
        <line x1="90" y1="95" x2="40" y2="150" stroke="#334155" strokeWidth="2" />
        <line x1="90" y1="95" x2="140" y2="150" stroke="#334155" strokeWidth="2" />
        {nodes.map((node) => {
          const isHot = highlight.has(node.id);
          return (
            <g key={node.id}>
              <circle
                cx={node.x}
                cy={node.y}
                r={12}
                className={isHot ? "fill-grid-danger" : "fill-grid-accent"}
                opacity={isHot ? 0.9 : 0.6}
              />
              <text
                x={node.x}
                y={node.y + 22}
                textAnchor="middle"
                className="fill-grid-muted text-[7px]"
              >
                {node.id}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export function DiagnosisPanel() {
  const { t } = useLocale();
  const {
    faultViews,
    selectedFault,
    selectFault,
    isLoadingDiagnosis,
    error,
    fetchDiagnosisHistory,
  } = useFaultStore();

  const [useMock, setUseMock] = useState(false);
  const [statusFilter, setStatusFilter] = useState<FaultStatus | "all">("all");
  const [search, setSearch] = useState("");
  const [localSelectedId, setLocalSelectedId] = useState<string | null>(null);
  const [showFeedback, setShowFeedback] = useState(false);
  const [feedbackNotes, setFeedbackNotes] = useState("");
  const [feedbackResult, setFeedbackResult] = useState<"correct" | "incorrect" | null>(null);
  const [showSimilarFaults, setShowSimilarFaults] = useState(false);
  const [showDiagnosticChain, setShowDiagnosticChain] = useState(true);
  const [showSimilarSection, setShowSimilarSection] = useState(false);

  useEffect(() => {
    fetchDiagnosisHistory(12);
  }, [fetchDiagnosisHistory]);

  useEffect(() => {
    if (error && faultViews.length === 0) {
      setUseMock(true);
    }
    if (!error && faultViews.length > 0) {
      setUseMock(false);
    }
  }, [error, faultViews.length]);

  const faults = useMock ? mockFaults : faultViews;
  const selectedId = useMock ? localSelectedId : selectedFault?.id ?? null;

  useEffect(() => {
    if (!faults.length) return;
    if (selectedId) return;
    const firstId = faults[0].id;
    if (useMock) {
      setLocalSelectedId(firstId);
    } else {
      selectFault(firstId);
    }
  }, [faults, selectedId, selectFault, useMock]);

  const filteredFaults = useMemo(() => {
    return faults.filter((fault) => {
      if (statusFilter !== "all" && fault.status !== statusFilter) {
        return false;
      }
      const query = search.trim().toLowerCase();
      if (!query) return true;
      return (
        fault.faultType.toLowerCase().includes(query) ||
        fault.location.toLowerCase().includes(query)
      );
    });
  }, [faults, search, statusFilter]);

  const activeFault = useMemo(() => {
    if (useMock) {
      return mockFaults.find((fault) => fault.id === selectedId) ?? null;
    }
    return selectedFault ?? null;
  }, [selectedId, selectedFault, useMock]);

  const stats = useMemo(() => {
    const total = faults.length;
    const active = faults.filter((fault) => fault.status !== "resolved").length;
    const avgConfidence =
      faults.reduce((sum, fault) => sum + fault.confidence, 0) / Math.max(total, 1);
    const critical = faults.filter((fault) => fault.severity === "critical").length;
    return { total, active, avgConfidence, critical };
  }, [faults]);

  const handleSelect = (faultId: string) => {
    if (useMock) {
      setLocalSelectedId(faultId);
    } else {
      selectFault(faultId);
    }
  };

  return (
    <div className="space-y-6 animate-[fadeIn_0.5s_ease-out]">
      <PageHeader
        icon={<FileSearch className="w-6 h-6" />}
        title={t('diagnosisPanel.title')}
        subtitle={t('diagnosisPanel.subtitle')}
        platform="fcds"
        badge={useMock ? { text: t('decisionCenter.mockData'), variant: 'warning' } : undefined}
        actions={
          <button
            onClick={() => fetchDiagnosisHistory(12)}
            className="btn-secondary btn-sm flex items-center gap-2"
          >
            <RefreshCw className={`w-4 h-4 ${isLoadingDiagnosis ? "animate-spin" : ""}`} />
            {t('common.refresh')}
          </button>
        }
      />

      <StatGrid columns={4}>
        <StatCard
          icon={<ClipboardList className="w-5 h-5" />}
          label={t('diagnosisPanel.totalDiagnoses')}
          value={stats.total}
          variant="default"
        />
        <StatCard
          icon={<Activity className="w-5 h-5" />}
          label={t('diagnosisPanel.activeFaults')}
          value={stats.active}
          variant="accent"
        />
        <StatCard
          icon={<Flame className="w-5 h-5" />}
          label={t('diagnosisPanel.criticalFaults')}
          value={stats.critical}
          variant="danger"
        />
        <StatCard
          icon={<ShieldCheck className="w-5 h-5" />}
          label={t('diagnosisPanel.averageConfidence')}
          value={`${(stats.avgConfidence * 100).toFixed(0)}%`}
          variant="success"
        />
      </StatGrid>

      {error && !useMock && (
        <div className="panel p-4 border border-orange-500/30 bg-orange-500/10">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-orange-400 text-sm">
              <AlertTriangle className="w-4 h-4" />
              {error}
            </div>
            <button
              onClick={() => setUseMock(true)}
              className="btn-secondary btn-sm"
            >
              {t('diagnosisPanel.switchToMock')}
            </button>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 space-y-6">
          {/* Primary Diagnosis Card (Hero) */}
          {activeFault && (
            <div className="panel-elevated p-6 rounded-2xl border-2 border-orange-500/30 bg-gradient-to-br from-orange-500/10 to-transparent">
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className="p-3 rounded-xl bg-orange-500/20 border border-orange-500/30">
                    <Flame className="w-6 h-6 text-orange-400" />
                  </div>
                  <div>
                    <h2 className="text-xl font-display font-bold text-grid-text">
                      {activeFault.faultType}
                    </h2>
                    <div className="flex items-center gap-2 mt-1">
                      <MapPin className="w-3 h-3 text-grid-muted" />
                      <p className="text-sm text-grid-muted">{activeFault.location}</p>
                    </div>
                  </div>
                </div>
                <span
                  className={`text-xs px-3 py-1.5 rounded-lg border font-semibold ${severityStyles[activeFault.severity].badge}`}
                >
                  {t(severityStyles[activeFault.severity].labelKey)}
                </span>
              </div>

              <div className="grid grid-cols-2 gap-4 mb-4">
                <div className="panel-inset p-3 rounded-lg">
                  <div className="text-xs text-grid-muted mb-1">{t('diagnosisPanel.detectedAt')}</div>
                  <div className="text-sm text-grid-text font-medium flex items-center gap-2">
                    <Clock className="w-3 h-3" />
                    {formatTime(activeFault.detectedAt)}
                  </div>
                </div>
                <div className="panel-inset p-3 rounded-lg">
                  <div className="text-xs text-grid-muted mb-1">{t('diagnosisPanel.confidence')}</div>
                  <div className="text-lg text-grid-text font-display font-bold">
                    {(activeFault.confidence * 100).toFixed(0)}%
                  </div>
                </div>
              </div>

              <div className="space-y-4">
                <div>
                  <div className="text-xs text-grid-muted uppercase tracking-wider mb-2">
                    {t('diagnosisPanel.rootCause')}
                  </div>
                  <div className="panel-inset p-3 rounded-lg text-sm text-grid-text">
                    {activeFault.rootCause}
                  </div>
                </div>

                <div>
                  <div className="text-xs text-grid-muted uppercase tracking-wider mb-2">
                    {t('diagnosisPanel.suggestedActions')}
                  </div>
                  <div className="space-y-2">
                    {activeFault.suggestedActions?.length ? (
                      activeFault.suggestedActions.map((action, index) => (
                        <div
                          key={action}
                          className="flex items-center gap-3 p-3 rounded-lg panel-inset hover:bg-grid-bg/60 transition-colors"
                        >
                          <div className="flex items-center justify-center w-6 h-6 rounded-full bg-green-500/20 text-green-400 text-xs font-bold">
                            {index + 1}
                          </div>
                          <span className="text-sm text-grid-text">{action}</span>
                        </div>
                      ))
                    ) : (
                      <div className="text-sm text-grid-muted">{t('diagnosisPanel.noActionsProvided')}</div>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-3 pt-2">
                  <button
                    onClick={() => setShowFeedback(true)}
                    className="btn-primary flex-1"
                  >
                    {t('diagnosisPanel.provideOutcome')}
                  </button>
                  <button
                    onClick={() => setShowSimilarFaults(true)}
                    className="btn-secondary flex items-center gap-2"
                  >
                    <Search className="w-4 h-4" />
                    {t('diagnosisPanel.findSimilar') || 'Find Similar'}
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Horizontal Timeline */}
          <div className="panel p-5">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                <Clock className="w-4 h-4 text-pink-400" />
                {t('diagnosisPanel.diagnosticTimeline')}
              </h3>
              <span className="text-xs text-grid-muted">{t('diagnosisPanel.last24h')}</span>
            </div>
            <div className="overflow-x-auto pb-2">
              <div className="flex gap-4 min-w-max">
                {faults.slice(0, 6).map((fault, index) => {
                  const severity = severityStyles[fault.severity];
                  const Icon = severity.icon;
                  return (
                    <button
                      key={fault.id}
                      onClick={() => handleSelect(fault.id)}
                      className={`flex-shrink-0 w-48 p-3 rounded-lg border transition-all ${
                        fault.id === selectedId
                          ? "border-pink-500/60 bg-pink-500/10 scale-105"
                          : "border-grid-border bg-grid-bg/40 hover:border-pink-500/40"
                      }`}
                    >
                      <div className="flex items-center gap-2 mb-2">
                        <Icon className="w-3 h-3 text-pink-400" />
                        <span className={`text-xs px-1.5 py-0.5 rounded border ${severity.badge}`}>
                          {t(severity.labelKey)}
                        </span>
                      </div>
                      <div className="text-sm text-grid-text font-medium truncate mb-1">
                        {fault.faultType}
                      </div>
                      <div className="text-xs text-grid-muted">
                        {new Date(fault.detectedAt).toLocaleTimeString()}
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Diagnostic Chain (Collapsible) */}
          {activeFault?.diagnosticChain?.length ? (
            <div className="panel p-5">
              <button
                onClick={() => setShowDiagnosticChain(!showDiagnosticChain)}
                className="w-full flex items-center justify-between mb-4"
              >
                <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                  <ClipboardList className="w-4 h-4 text-pink-400" />
                  {t('diagnosisPanel.diagnosticChain')}
                </h3>
                <ChevronDown
                  className={`w-4 h-4 text-grid-muted transition-transform ${
                    showDiagnosticChain ? "rotate-180" : ""
                  }`}
                />
              </button>
              {showDiagnosticChain && (
                <div className="space-y-3">
                  {activeFault.diagnosticChain.map((step) => (
                    <div
                      key={step.step}
                      className="p-4 rounded-lg border border-grid-border bg-grid-bg/40"
                    >
                      <div className="flex items-center justify-between text-xs text-grid-muted mb-2">
                        <span className="flex items-center gap-2">
                          <div className="w-6 h-6 rounded-full bg-pink-500/20 text-pink-400 flex items-center justify-center text-xs font-bold">
                            {step.step}
                          </div>
                          {t('decisionCenter.step')} {step.step}
                        </span>
                        <span>{formatTime(step.timestamp)}</span>
                      </div>
                      <p className="text-sm text-grid-text mb-2">{step.analysis}</p>
                      <div className="text-xs text-grid-muted">
                        <span className="font-medium">{t('diagnosisPanel.evidence')}:</span>
                        <ul className="mt-1 space-y-1">
                          {step.evidence.map((ev) => (
                            <li key={ev} className="flex items-center gap-2">
                              <CheckCircle2 className="w-3 h-3 text-green-400" />
                              {ev}
                            </li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : null}

          {/* Similar Faults (Collapsible Section) */}
          <div className="panel p-5">
            <button
              onClick={() => setShowSimilarSection(!showSimilarSection)}
              className="w-full flex items-center justify-between mb-4"
            >
              <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                <Search className="w-4 h-4 text-pink-400" />
                {t('diagnosisPanel.similarFaults') || 'Similar Historical Faults'}
              </h3>
              <ChevronDown
                className={`w-4 h-4 text-grid-muted transition-transform ${
                  showSimilarSection ? "rotate-180" : ""
                }`}
              />
            </button>
            {showSimilarSection && activeFault && (
              <div className="space-y-2">
                {[
                  { id: 'SIM-001', type: activeFault.faultType, location: 'Substation B / Transformer T1', date: '2023-12-15', similarity: 0.94 },
                  { id: 'SIM-002', type: activeFault.faultType, location: 'Substation C / Transformer T3', date: '2023-11-22', similarity: 0.87 },
                  { id: 'SIM-003', type: activeFault.faultType, location: 'Substation A / Transformer T4', date: '2023-09-08', similarity: 0.82 },
                ].map((similar) => (
                  <div
                    key={similar.id}
                    className="p-3 rounded-lg border border-grid-border bg-grid-bg/40 hover:border-pink-500/30 cursor-pointer transition-colors"
                  >
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-xs font-mono text-grid-muted">{similar.id}</span>
                      <span className="text-xs px-2 py-0.5 rounded-full bg-pink-500/20 text-pink-400">
                        {(similar.similarity * 100).toFixed(0)}% match
                      </span>
                    </div>
                    <div className="text-sm text-grid-text font-medium mb-1">{similar.type}</div>
                    <div className="flex items-center justify-between text-xs text-grid-muted">
                      <span className="flex items-center gap-1">
                        <MapPin className="w-3 h-3" />
                        {similar.location}
                      </span>
                      <span>{similar.date}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Filter Bar */}
          <FilterBar
            searchValue={search}
            onSearchChange={setSearch}
            searchPlaceholder={t('diagnosisPanel.searchPlaceholder')}
            filters={[
              {
                key: 'status',
                label: t('diagnosisPanel.status') || 'Status',
                value: statusFilter,
                onChange: (value) => setStatusFilter(value as FaultStatus | "all"),
                options: [
                  { value: 'all', label: t('diagnosisPanel.allStatus') },
                  { value: 'detected', label: t('diagnosisPanel.detected') },
                  { value: 'analyzing', label: t('diagnosisPanel.analyzing') },
                  { value: 'diagnosed', label: t('diagnosisPanel.diagnosed') },
                  { value: 'resolved', label: t('diagnosisPanel.resolved') },
                ],
              },
            ]}
          />

          {/* Fault List */}
          <div className="panel p-4">
            <h3 className="text-sm font-semibold text-grid-text mb-3">
              {t('diagnosisPanel.faultList') || 'All Diagnoses'}
            </h3>
            <div className="space-y-2 max-h-[600px] overflow-y-auto">
              {filteredFaults.length === 0 && (
                <div className="text-sm text-grid-muted text-center py-4">
                  {t('diagnosisPanel.noDiagnosisRecords')}
                </div>
              )}
              {filteredFaults.map((fault) => {
                const severity = severityStyles[fault.severity];
                const Icon = severity.icon;
                const isSelected = fault.id === selectedId;
                return (
                  <button
                    key={fault.id}
                    onClick={() => handleSelect(fault.id)}
                    className={`w-full text-left p-3 rounded-lg border transition-all ${
                      isSelected
                        ? "border-pink-500/60 bg-pink-500/10"
                        : "border-grid-border bg-grid-bg/40 hover:border-pink-500/40"
                    }`}
                  >
                    <div className="flex items-center gap-2 mb-1">
                      <Icon className="w-3 h-3 text-pink-400" />
                      <span className={`text-xs px-1.5 py-0.5 rounded border ${severity.badge}`}>
                        {t(severity.labelKey)}
                      </span>
                    </div>
                    <div className="text-sm text-grid-text font-medium mb-1 line-clamp-1">
                      {fault.faultType}
                    </div>
                    <div className="text-xs text-grid-muted line-clamp-1">
                      {fault.location}
                    </div>
                    <div className="flex items-center gap-2 text-xs text-grid-muted mt-2">
                      <span>{(fault.confidence * 100).toFixed(0)}%</span>
                      <span>•</span>
                      <span>{t(statusLabelKeys[fault.status])}</span>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Topology Overlay */}
          <TopologyOverlay fault={activeFault} t={t} />
        </div>
      </div>

      {showFeedback && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50">
          <div className="panel p-6 w-full max-w-md">
            <h3 className="text-lg font-display font-bold text-grid-text">{t('diagnosisPanel.outcomeFeedback')}</h3>
            <p className="text-sm text-grid-muted mt-1">
              {t('diagnosisPanel.confirmDiagnosis')}
            </p>
            <div className="mt-4 flex gap-2">
              <button
                onClick={() => setFeedbackResult("correct")}
                className={`btn-secondary btn-sm flex items-center gap-1 ${
                  feedbackResult === "correct" ? "bg-grid-success/20" : ""
                }`}
              >
                <CheckCircle2 className="w-4 h-4" />
                {t('diagnosisPanel.correct')}
              </button>
              <button
                onClick={() => setFeedbackResult("incorrect")}
                className={`btn-secondary btn-sm flex items-center gap-1 ${
                  feedbackResult === "incorrect" ? "bg-grid-danger/20" : ""
                }`}
              >
                <AlertTriangle className="w-4 h-4" />
                {t('diagnosisPanel.incorrect')}
              </button>
            </div>
            <textarea
              value={feedbackNotes}
              onChange={(event) => setFeedbackNotes(event.target.value)}
              className="mt-4 w-full h-24 bg-grid-bg/60 border border-grid-border rounded-lg p-3 text-sm text-grid-text"
              placeholder={t('diagnosisPanel.optionalNotes')}
            />
            <div className="mt-4 flex items-center justify-between">
              <span className="text-xs text-grid-muted">{feedbackNotes.length} {t('diagnosisPanel.chars')}</span>
              <div className="flex items-center gap-2">
                <button onClick={() => setShowFeedback(false)} className="btn-ghost btn-sm">
                  {t('common.cancel')}
                </button>
                <button
                  onClick={() => setShowFeedback(false)}
                  className="btn-primary btn-sm"
                >
                  {t('common.submit')}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {isLoadingDiagnosis && (
        <div className="fixed bottom-6 right-6 panel px-4 py-3 flex items-center gap-2">
          <Activity className="w-4 h-4 text-grid-accent animate-spin" />
          <span className="text-xs text-grid-muted">{t('diagnosisPanel.loadingHistory')}</span>
        </div>
      )}

      {/* Similar Faults Modal */}
      {showSimilarFaults && activeFault && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50">
          <div className="panel p-6 w-full max-w-lg">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-display font-bold text-grid-text flex items-center gap-2">
                <Search className="w-5 h-5 text-grid-accent" />
                {t('diagnosisPanel.similarFaults') || 'Similar Faults'}
              </h3>
              <button
                onClick={() => setShowSimilarFaults(false)}
                className="text-grid-muted hover:text-grid-text"
              >
                <XCircle className="w-5 h-5" />
              </button>
            </div>
            <p className="text-sm text-grid-muted mb-4">
              {t('diagnosisPanel.similarFaultsDesc') || 'Historical faults similar to:'} <span className="text-grid-text font-medium">{activeFault.faultType}</span>
            </p>

            <div className="space-y-3 max-h-80 overflow-y-auto">
              {/* Generate mock similar faults based on type */}
              {[
                { id: 'SIM-001', type: activeFault.faultType, location: 'Substation B / Transformer T1', date: '2023-12-15', similarity: 0.94 },
                { id: 'SIM-002', type: activeFault.faultType, location: 'Substation C / Transformer T3', date: '2023-11-22', similarity: 0.87 },
                { id: 'SIM-003', type: activeFault.faultType, location: 'Substation A / Transformer T4', date: '2023-09-08', similarity: 0.82 },
              ].map((similar) => (
                <div
                  key={similar.id}
                  className="p-3 rounded-lg border border-grid-border bg-grid-bg/40 hover:border-grid-accent/30 cursor-pointer transition-colors"
                  onClick={() => {
                    setShowSimilarFaults(false);
                    // Could navigate to historical fault or show details
                  }}
                >
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-mono text-grid-muted">{similar.id}</span>
                    <span className="text-xs px-2 py-0.5 rounded-full bg-grid-accent/20 text-grid-accent">
                      {(similar.similarity * 100).toFixed(0)}% match
                    </span>
                  </div>
                  <div className="text-sm text-grid-text font-medium">{similar.type}</div>
                  <div className="flex items-center justify-between mt-2 text-xs text-grid-muted">
                    <span className="flex items-center gap-1">
                      <MapPin className="w-3 h-3" />
                      {similar.location}
                    </span>
                    <span>{similar.date}</span>
                  </div>
                </div>
              ))}
            </div>

            <div className="mt-4 flex justify-end">
              <button
                onClick={() => setShowSimilarFaults(false)}
                className="btn-secondary btn-sm"
              >
                {t('common.close') || 'Close'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default DiagnosisPanel;
