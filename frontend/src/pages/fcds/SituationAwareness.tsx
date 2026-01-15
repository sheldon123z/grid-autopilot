import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  Gauge,
  RefreshCw,
  ShieldAlert,
  Signal,
  Sparkles,
  ThermometerSun,
  Wifi,
  WifiOff,
} from "lucide-react";
import {
  getSituationLevelBg,
  getSituationLevelColor,
  getSituationLevelLabel,
  getTimeHorizonLabel,
} from "../../types/decision";
import type { TimeHorizon } from "../../types/decision";
import { useDecisionStore } from "../../stores";
import { useLocale } from "../../hooks/useLocale";

const fallbackRisks: Record<string, number> = {
  "BUS-110-A": 0.2,
  "BUS-110-B": 0.35,
  "LINE-110-4": 0.5,
  "TRANS-T2": 0.72,
  "TRANS-T3": 0.4,
  "LINE-220-1": 0.6,
  "LINE-220-2": 0.3,
  "BUS-35-A": 0.45,
  "BUS-35-B": 0.55,
  "GEN-01": 0.25,
  "LOAD-07": 0.33,
  "LOAD-09": 0.41,
  "CB-35-02": 0.58,
  "CB-110-09": 0.29,
  "LINE-110-9": 0.63,
  "LINE-110-10": 0.21,
};

function riskToColor(value: number) {
  if (value >= 0.8) return "bg-grid-danger";
  if (value >= 0.6) return "bg-orange-500";
  if (value >= 0.4) return "bg-grid-warning";
  if (value >= 0.2) return "bg-grid-info";
  return "bg-grid-success";
}

export function SituationAwareness() {
  const { t } = useLocale();
  const {
    currentStatus,
    currentScore,
    predictions,
    isEvaluating,
    error,
    lastUpdated,
    useMockData,
    fetchStatus,
    evaluateSituation,
    checkApiStatus,
    setUseMockData,
  } = useDecisionStore();

  const [live, setLive] = useState(true);
  const [warningThreshold, setWarningThreshold] = useState(0.6);
  const [criticalThreshold, setCriticalThreshold] = useState(0.8);

  useEffect(() => {
    setUseMockData(true);
    fetchStatus();
    evaluateSituation();
    checkApiStatus();
  }, [checkApiStatus, evaluateSituation, fetchStatus, setUseMockData]);

  useEffect(() => {
    if (!live) return;
    const interval = setInterval(() => {
      fetchStatus();
      evaluateSituation();
    }, 15000);
    return () => clearInterval(interval);
  }, [evaluateSituation, fetchStatus, live]);

  const riskMap = currentScore?.node_risks ?? fallbackRisks;

  const heatmapCells = useMemo(() => {
    return Object.entries(riskMap)
      .slice(0, 16)
      .map(([id, value]) => ({ id, value }));
  }, [riskMap]);

  const statusLevel = currentStatus?.situation_level ?? currentScore?.situation_level ?? "normal";

  return (
    <div className="space-y-6 animate-[fadeIn_0.5s_ease-out]">
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div>
          <h1 className="text-2xl font-display font-bold text-grid-text flex items-center gap-3">
            <div className="p-2 rounded-xl bg-gradient-to-br from-grid-accent/20 to-blue-500/20 border border-grid-accent/30">
              <Activity className="w-6 h-6 text-grid-accent" />
            </div>
            {t('situationAwareness.title')}
          </h1>
          <p className="text-sm text-grid-muted mt-1">
            {t('situationAwareness.subtitle')}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 text-xs text-grid-muted">
            {live ? <Wifi className="w-4 h-4 text-grid-success" /> : <WifiOff className="w-4 h-4" />}
            {live ? t('situationAwareness.live') : t('situationAwareness.paused')}
          </div>
          <button onClick={() => setLive((prev) => !prev)} className="btn-secondary btn-sm">
            {live ? t('situationAwareness.pauseUpdates') : t('situationAwareness.resumeUpdates')}
          </button>
          <button onClick={() => evaluateSituation()} className="btn-secondary btn-sm">
            <RefreshCw className={`w-4 h-4 ${isEvaluating ? "animate-spin" : ""}`} />
          </button>
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="panel p-4">
          <div className="text-xs text-grid-muted">{t('situationAwareness.situationLevel')}</div>
          <div className={`mt-2 text-lg font-display font-bold ${getSituationLevelColor(statusLevel)}`}>
            {getSituationLevelLabel(statusLevel)}
          </div>
        </div>
        <div className="panel p-4">
          <div className="text-xs text-grid-muted">{t('situationAwareness.overallScore')}</div>
          <div className="mt-2 text-2xl font-display font-bold text-grid-text">
            {currentStatus ? (currentStatus.overall_score * 100).toFixed(0) : "--"}%
          </div>
        </div>
        <div className="panel p-4">
          <div className="text-xs text-grid-muted">{t('situationAwareness.activeAlarms')}</div>
          <div className="mt-2 text-2xl font-display font-bold text-grid-text">
            {currentStatus?.active_alarms ?? 0}
          </div>
        </div>
        <div className="panel p-4">
          <div className="text-xs text-grid-muted">{t('situationAwareness.confidence')}</div>
          <div className="mt-2 text-2xl font-display font-bold text-grid-text">
            {currentStatus ? (currentStatus.confidence * 100).toFixed(0) : "--"}%
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-4">
          <div className="panel p-5">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-grid-accent" />
                {t('situationAwareness.stGnnPrediction')}
              </h3>
              {lastUpdated && (
                <span className="text-xs text-grid-muted">{t('situationAwareness.updated')} {new Date(lastUpdated).toLocaleTimeString()}</span>
              )}
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              {(["immediate", "short_term", "long_term"] as TimeHorizon[]).map((horizon) => {
                const prediction = predictions?.[horizon];
                return (
                  <div
                    key={horizon}
                    className={`rounded-lg border p-4 ${
                      prediction ? "border-grid-accent/40" : "border-grid-border"
                    }`}
                  >
                    <div className="text-xs text-grid-muted">{getTimeHorizonLabel(horizon)}</div>
                    <div className="mt-2 text-xl font-display font-bold text-grid-text">
                      {prediction ? `${(prediction.predicted_risk * 100).toFixed(1)}%` : "--"}
                    </div>
                    <div className="mt-2 text-xs text-grid-muted">
                      {prediction ? `${t('situationAwareness.trend')}: ${prediction.risk_trend}` : t('situationAwareness.noData')}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="panel p-5">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                <ThermometerSun className="w-4 h-4 text-grid-accent" />
                {t('situationAwareness.riskHeatmap')}
              </h3>
              <span className="text-xs text-grid-muted">{t('situationAwareness.topRiskNodes')}</span>
            </div>
            <div className="grid grid-cols-4 gap-2">
              {heatmapCells.map((cell) => (
                <div
                  key={cell.id}
                  className="p-2 rounded-lg bg-grid-bg/60 border border-grid-border"
                >
                  <div className={`h-2 rounded-full ${riskToColor(cell.value)}`} />
                  <div className="mt-2 text-xs text-grid-text truncate">{cell.id}</div>
                  <div className="text-xs text-grid-muted">{(cell.value * 100).toFixed(0)}%</div>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="space-y-4">
          <div className={`panel p-5 ${getSituationLevelBg(statusLevel)}`}>
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-grid-text">{t('situationAwareness.healthSummary')}</h3>
              <Signal className="w-4 h-4 text-grid-accent" />
            </div>
            <div className="mt-4 space-y-3 text-sm text-grid-text">
              <div className="flex items-center justify-between">
                <span>{t('situationAwareness.highRiskNodes')}</span>
                <span className="font-mono text-grid-text">
                  {currentScore?.high_risk_nodes.length ?? 0}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span>{t('situationAwareness.recommendations')}</span>
                <span className="font-mono text-grid-text">
                  {currentScore?.recommendations.length ?? 0}
                </span>
              </div>
              {useMockData && (
                <div className="text-xs text-grid-warning">{t('situationAwareness.mockDataEnabled')}</div>
              )}
            </div>
          </div>

          <div className="panel p-5">
            <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
              <ShieldAlert className="w-4 h-4 text-grid-accent" />
              {t('situationAwareness.alertThresholds')}
            </h3>
            <div className="mt-4 space-y-4">
              <div>
                <div className="flex items-center justify-between text-xs text-grid-muted">
                  <span>{t('situationAwareness.warningThreshold')}</span>
                  <span>{(warningThreshold * 100).toFixed(0)}%</span>
                </div>
                <input
                  type="range"
                  min={0.3}
                  max={0.9}
                  step={0.05}
                  value={warningThreshold}
                  onChange={(event) => setWarningThreshold(Number(event.target.value))}
                  className="w-full mt-2"
                />
              </div>
              <div>
                <div className="flex items-center justify-between text-xs text-grid-muted">
                  <span>{t('situationAwareness.criticalThreshold')}</span>
                  <span>{(criticalThreshold * 100).toFixed(0)}%</span>
                </div>
                <input
                  type="range"
                  min={0.5}
                  max={0.95}
                  step={0.05}
                  value={criticalThreshold}
                  onChange={(event) => setCriticalThreshold(Number(event.target.value))}
                  className="w-full mt-2"
                />
              </div>
              <p className="text-xs text-grid-muted">
                {t('situationAwareness.alertThresholdsNote')}
              </p>
            </div>
          </div>

          <div className="panel p-4 border border-grid-border">
            <div className="flex items-center gap-2 text-sm text-grid-muted">
              {error ? <AlertTriangle className="w-4 h-4 text-grid-danger" /> : <Gauge className="w-4 h-4 text-grid-accent" />}
              {error ? error : t('situationAwareness.serviceHealthy')}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default SituationAwareness;
