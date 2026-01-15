import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  ChevronRight,
  ClipboardList,
  FileSearch,
  Flame,
  MapPin,
  RefreshCw,
  ShieldCheck,
  XCircle,
  Search,
  ArrowRight,
} from "lucide-react";
import { useFaultStore } from "../../stores";
import { useLocale } from "../../hooks/useLocale";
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
  const [similarFaults, setSimilarFaults] = useState<Array<{ fault: FaultDiagnosisView; similarity: number }>>([]);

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
      <div className="flex items-start justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-display font-bold text-grid-text flex items-center gap-3">
            <div className="p-2 rounded-xl bg-gradient-to-br from-grid-accent/20 to-cyan-500/20 border border-grid-accent/30">
              <FileSearch className="w-6 h-6 text-grid-accent" />
            </div>
            {t('diagnosisPanel.title')}
          </h1>
          <p className="text-sm text-grid-muted mt-1">
            {t('diagnosisPanel.subtitle')}
          </p>
        </div>
        <div className="flex items-center gap-3">
          {useMock && (
            <span className="text-xs px-2 py-1 rounded-full bg-grid-warning/20 text-grid-warning border border-grid-warning/30">
              {t('decisionCenter.mockData')}
            </span>
          )}
          <button
            onClick={() => fetchDiagnosisHistory(12)}
            className="btn-secondary btn-sm flex items-center gap-2"
          >
            <RefreshCw className={`w-4 h-4 ${isLoadingDiagnosis ? "animate-spin" : ""}`} />
            {t('common.refresh')}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="panel p-4">
          <div className="text-xs text-grid-muted">{t('diagnosisPanel.totalDiagnoses')}</div>
          <div className="text-2xl font-display font-bold text-grid-text mt-2">
            {stats.total}
          </div>
        </div>
        <div className="panel p-4">
          <div className="text-xs text-grid-muted">{t('diagnosisPanel.activeFaults')}</div>
          <div className="text-2xl font-display font-bold text-grid-text mt-2">
            {stats.active}
          </div>
        </div>
        <div className="panel p-4">
          <div className="text-xs text-grid-muted">{t('diagnosisPanel.criticalFaults')}</div>
          <div className="text-2xl font-display font-bold text-grid-danger mt-2">
            {stats.critical}
          </div>
        </div>
        <div className="panel p-4">
          <div className="text-xs text-grid-muted">{t('diagnosisPanel.averageConfidence')}</div>
          <div className="text-2xl font-display font-bold text-grid-text mt-2">
            {(stats.avgConfidence * 100).toFixed(0)}%
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-4">
          <div className="panel p-4">
            <div className="flex flex-wrap items-center gap-3 mb-4">
              <div className="relative flex-1 min-w-[220px]">
                <input
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  placeholder={t('diagnosisPanel.searchPlaceholder')}
                  className="w-full bg-grid-bg/60 border border-grid-border rounded-lg px-3 py-2 text-sm text-grid-text focus:outline-none focus:ring-2 focus:ring-grid-accent/40"
                />
              </div>
              <select
                value={statusFilter}
                onChange={(event) => setStatusFilter(event.target.value as FaultStatus | "all")}
                className="bg-grid-bg/60 border border-grid-border rounded-lg px-3 py-2 text-sm text-grid-text"
              >
                <option value="all">{t('diagnosisPanel.allStatus')}</option>
                <option value="detected">{t('diagnosisPanel.detected')}</option>
                <option value="analyzing">{t('diagnosisPanel.analyzing')}</option>
                <option value="diagnosed">{t('diagnosisPanel.diagnosed')}</option>
                <option value="resolved">{t('diagnosisPanel.resolved')}</option>
              </select>
            </div>

            <div className="space-y-3">
              {filteredFaults.length === 0 && (
                <div className="text-sm text-grid-muted">{t('diagnosisPanel.noDiagnosisRecords')}</div>
              )}
              {filteredFaults.map((fault) => {
                const severity = severityStyles[fault.severity];
                const Icon = severity.icon;
                const isSelected = fault.id === selectedId;
                return (
                  <button
                    key={fault.id}
                    onClick={() => handleSelect(fault.id)}
                    className={`w-full text-left p-4 rounded-xl border transition-all ${
                      isSelected
                        ? "border-grid-accent/60 bg-grid-accent/10"
                        : "border-grid-border bg-grid-bg/40 hover:border-grid-accent/40"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <div className="flex items-center gap-2">
                          <Icon className="w-4 h-4 text-grid-accent" />
                          <span className="font-semibold text-grid-text">{fault.faultType}</span>
                        </div>
                        <p className="text-xs text-grid-muted mt-1">{fault.location}</p>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className={`text-xs px-2 py-0.5 rounded-full border ${severity.badge}`}>
                          {t(severity.labelKey)}
                        </span>
                        <ChevronRight className="w-4 h-4 text-grid-muted" />
                      </div>
                    </div>
                    <div className="flex items-center gap-3 text-xs text-grid-muted mt-3">
                      <span>{t(statusLabelKeys[fault.status])}</span>
                      <span>{(fault.confidence * 100).toFixed(0)}% {t('diagnosisPanel.confidence')}</span>
                      <span>{formatTime(fault.detectedAt)}</span>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="panel p-4">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                <ClipboardList className="w-4 h-4 text-grid-accent" />
                {t('diagnosisPanel.diagnosticTimeline')}
              </h3>
              <span className="text-xs text-grid-muted">{t('diagnosisPanel.last24h')}</span>
            </div>
            <div className="space-y-3">
              {faults.slice(0, 4).map((fault) => (
                <div key={fault.id} className="flex items-start gap-3">
                  <div className="mt-1 h-2 w-2 rounded-full bg-grid-accent" />
                  <div className="flex-1">
                    <div className="text-sm text-grid-text">{fault.faultType}</div>
                    <div className="text-xs text-grid-muted">{formatTime(fault.detectedAt)}</div>
                  </div>
                  <span className="text-xs text-grid-muted">{t(statusLabelKeys[fault.status])}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="space-y-4">
          <div className="panel p-5">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-grid-text">{t('diagnosisPanel.diagnosisDetail')}</h3>
              {activeFault && (
                <span
                  className={`text-xs px-2 py-0.5 rounded-full border ${severityStyles[activeFault.severity].badge}`}
                >
                  {t(severityStyles[activeFault.severity].labelKey)}
                </span>
              )}
            </div>
            {!activeFault && (
              <div className="text-sm text-grid-muted mt-4">{t('diagnosisPanel.selectDiagnosis')}</div>
            )}
            {activeFault && (
              <div className="mt-4 space-y-4">
                <div>
                  <div className="text-xs text-grid-muted">{t('diagnosisPanel.location')}</div>
                  <div className="text-sm text-grid-text mt-1">{activeFault.location}</div>
                </div>
                <div>
                  <div className="text-xs text-grid-muted">{t('diagnosisPanel.rootCause')}</div>
                  <div className="text-sm text-grid-text mt-1">{activeFault.rootCause}</div>
                </div>
                <div>
                  <div className="text-xs text-grid-muted">{t('diagnosisPanel.suggestedActions')}</div>
                  <ul className="mt-2 space-y-1 text-sm text-grid-text">
                    {activeFault.suggestedActions?.length ? (
                      activeFault.suggestedActions.map((action) => (
                        <li key={action} className="flex items-center gap-2">
                          <CheckCircle2 className="w-4 h-4 text-grid-success" />
                          {action}
                        </li>
                      ))
                    ) : (
                      <li className="text-grid-muted">{t('diagnosisPanel.noActionsProvided')}</li>
                    )}
                  </ul>
                </div>
                <div>
                  <div className="text-xs text-grid-muted">{t('diagnosisPanel.diagnosticChain')}</div>
                  <div className="mt-2 space-y-2">
                    {activeFault.diagnosticChain?.length ? (
                      activeFault.diagnosticChain.map((step) => (
                        <div
                          key={step.step}
                          className="p-3 rounded-lg border border-grid-border bg-grid-bg/40"
                        >
                          <div className="flex items-center justify-between text-xs text-grid-muted">
                            <span>{t('decisionCenter.step')} {step.step}</span>
                            <span>{formatTime(step.timestamp)}</span>
                          </div>
                          <p className="text-sm text-grid-text mt-2">{step.analysis}</p>
                          <div className="mt-2 text-xs text-grid-muted">
                            <span className="font-medium">{t('diagnosisPanel.evidence')}:</span>
                            <ul className="mt-1 list-disc list-inside">
                              {step.evidence.map((ev) => (
                                <li key={ev}>{ev}</li>
                              ))}
                            </ul>
                          </div>
                        </div>
                      ))
                    ) : (
                      <div className="text-sm text-grid-muted">{t('diagnosisPanel.noDiagnosticChain')}</div>
                    )}
                  </div>
                </div>
                <div className="flex items-center gap-2 flex-wrap">
                  <button
                    onClick={() => setShowFeedback(true)}
                    className="btn-primary btn-sm"
                  >
                    {t('diagnosisPanel.provideOutcome')}
                  </button>
                  <button
                    onClick={() => setShowSimilarFaults(true)}
                    className="btn-secondary btn-sm flex items-center gap-1"
                  >
                    <Search className="w-3 h-3" />
                    {t('diagnosisPanel.findSimilar') || 'Find Similar'}
                  </button>
                  {feedbackResult && (
                    <span className="text-xs text-grid-muted">
                      {t('diagnosisPanel.outcomeRecorded')}: {feedbackResult === 'correct' ? t('diagnosisPanel.correct') : t('diagnosisPanel.incorrect')}
                    </span>
                  )}
                </div>
              </div>
            )}
          </div>

          <TopologyOverlay fault={activeFault} t={t} />

          {error && !useMock && (
            <div className="panel p-4 border border-grid-danger/30">
              <div className="flex items-center gap-2 text-grid-danger text-sm">
                <XCircle className="w-4 h-4" />
                {error}
              </div>
              <button
                onClick={() => setUseMock(true)}
                className="mt-3 btn-secondary btn-sm"
              >
                {t('diagnosisPanel.switchToMock')}
              </button>
            </div>
          )}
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
