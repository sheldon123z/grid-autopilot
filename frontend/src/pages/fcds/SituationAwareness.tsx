import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  Gauge,
  RefreshCw,
  Settings,
  ShieldAlert,
  Signal,
  Sparkles,
  ThermometerSun,
  TrendingUp,
  Wifi,
  WifiOff,
  X,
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
import { PageHeader } from "../../components/ui/PageHeader";
import { StatCard, StatGrid } from "../../components/ui/StatCard";
import { EChartsWrapper } from "../../components/ui/EChartsWrapper";
import type { EChartsOption } from "echarts";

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
  const [showSettings, setShowSettings] = useState(false);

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

  // Prepare chart data for risk prediction
  const predictionChartOption: EChartsOption = useMemo(() => {
    const horizons: TimeHorizon[] = ["immediate", "short_term", "long_term"];
    const data = horizons.map((h) => {
      const pred = predictions?.[h];
      return pred ? pred.predicted_risk * 100 : 0;
    });

    return {
      grid: { left: 60, right: 20, top: 40, bottom: 50 },
      xAxis: {
        type: 'category',
        data: horizons.map((h) => getTimeHorizonLabel(h)),
      },
      yAxis: {
        type: 'value',
        name: t('situationAwareness.riskPercentage') || 'Risk %',
        max: 100,
      },
      series: [
        {
          name: t('situationAwareness.predictedRisk') || 'Predicted Risk',
          type: 'bar',
          data,
          itemStyle: {
            color: {
              type: 'linear',
              x: 0,
              y: 0,
              x2: 0,
              y2: 1,
              colorStops: [
                { offset: 0, color: '#f97316' }, // orange-500
                { offset: 1, color: '#fb923c' }, // orange-400
              ],
            },
            borderRadius: [6, 6, 0, 0],
          },
        },
      ],
      tooltip: {
        trigger: 'axis',
        formatter: (params: any) => {
          const item = params[0];
          return `${item.axisValue}<br/>${item.marker}${item.seriesName}: ${item.value.toFixed(1)}%`;
        },
      },
    };
  }, [predictions, t]);

  return (
    <div className="space-y-6 animate-[fadeIn_0.5s_ease-out]">
      {/* Real-time Status Banner */}
      <div className={`panel-elevated p-4 rounded-2xl border ${getSituationLevelBg(statusLevel)} border-orange-500/30`}>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className="p-3 rounded-xl bg-orange-500/20 border border-orange-500/30">
              <Activity className="w-6 h-6 text-orange-400" />
            </div>
            <div>
              <div className="flex items-center gap-3 mb-1">
                <h2 className="text-xl font-display font-bold text-grid-text">
                  {t('situationAwareness.title')}
                </h2>
                <span className={`px-3 py-1 rounded-lg border font-semibold ${getSituationLevelBg(statusLevel)} ${getSituationLevelColor(statusLevel)}`}>
                  {getSituationLevelLabel(statusLevel)}
                </span>
                <div className="flex items-center gap-2 text-xs text-grid-muted">
                  {live ? <Wifi className="w-4 h-4 text-green-400" /> : <WifiOff className="w-4 h-4" />}
                  {live ? t('situationAwareness.live') : t('situationAwareness.paused')}
                </div>
              </div>
              <p className="text-sm text-grid-muted">{t('situationAwareness.subtitle')}</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowSettings(true)}
              className="btn-secondary btn-sm flex items-center gap-2"
            >
              <Settings className="w-4 h-4" />
              {t('situationAwareness.settings') || 'Settings'}
            </button>
            <button onClick={() => setLive((prev) => !prev)} className="btn-secondary btn-sm">
              {live ? t('situationAwareness.pauseUpdates') : t('situationAwareness.resumeUpdates')}
            </button>
            <button onClick={() => evaluateSituation()} className="btn-secondary btn-sm">
              <RefreshCw className={`w-4 h-4 ${isEvaluating ? "animate-spin" : ""}`} />
            </button>
          </div>
        </div>

        {lastUpdated && (
          <div className="mt-3 text-xs text-grid-muted">
            {t('situationAwareness.updated')} {new Date(lastUpdated).toLocaleTimeString()}
            {useMockData && " (模拟数据)"}
          </div>
        )}
      </div>

      <StatGrid columns={4}>
        <StatCard
          icon={<Signal className="w-5 h-5" />}
          label={t('situationAwareness.overallScore')}
          value={currentStatus ? `${(currentStatus.overall_score * 100).toFixed(0)}%` : "--"}
          variant="accent"
        />
        <StatCard
          icon={<AlertTriangle className="w-5 h-5" />}
          label={t('situationAwareness.activeAlarms')}
          value={currentStatus?.active_alarms ?? 0}
          variant="warning"
        />
        <StatCard
          icon={<ThermometerSun className="w-5 h-5" />}
          label={t('situationAwareness.highRiskNodes')}
          value={currentScore?.high_risk_nodes.length ?? 0}
          variant="danger"
        />
        <StatCard
          icon={<ShieldAlert className="w-5 h-5" />}
          label={t('situationAwareness.confidence')}
          value={currentStatus ? `${(currentStatus.confidence * 100).toFixed(0)}%` : "--"}
          variant="success"
        />
      </StatGrid>

      {error && (
        <div className="panel p-4 border border-orange-500/30 bg-orange-500/10">
          <div className="flex items-center gap-2 text-orange-400 text-sm">
            <AlertTriangle className="w-4 h-4" />
            {error}
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 space-y-6">
          {/* Main Prediction Chart */}
          <div className="panel p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-display font-bold text-grid-text flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-orange-400" />
                {t('situationAwareness.stGnnPrediction')}
              </h3>
              <TrendingUp className="w-5 h-5 text-orange-400" />
            </div>
            <EChartsWrapper
              option={predictionChartOption}
              loading={isEvaluating}
              height={400}
              skeletonType="bar"
            />
          </div>

          {/* Time Horizon Details */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {(["immediate", "short_term", "long_term"] as TimeHorizon[]).map((horizon) => {
              const prediction = predictions?.[horizon];
              return (
                <div
                  key={horizon}
                  className={`panel p-4 rounded-xl border-2 transition-all ${
                    prediction ? "border-orange-500/40 bg-orange-500/5" : "border-grid-border"
                  }`}
                >
                  <div className="text-xs text-grid-muted uppercase tracking-wider mb-2">
                    {getTimeHorizonLabel(horizon)}
                  </div>
                  <div className="text-2xl font-display font-bold text-grid-text mb-2">
                    {prediction ? `${(prediction.predicted_risk * 100).toFixed(1)}%` : "--"}
                  </div>
                  <div className="text-xs text-grid-muted">
                    {prediction
                      ? `${t('situationAwareness.trend')}: ${prediction.risk_trend}`
                      : t('situationAwareness.noData')}
                  </div>
                  {prediction?.warnings.length ? (
                    <div className="mt-2 text-xs text-orange-400 line-clamp-2">
                      {prediction.warnings[0]}
                    </div>
                  ) : null}
                </div>
              );
            })}
          </div>

          {/* Risk Zones Heatmap (Interactive Map View) */}
          <div className="panel p-5">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-semibold text-grid-text flex items-center gap-2">
                <ThermometerSun className="w-4 h-4 text-orange-400" />
                {t('situationAwareness.riskHeatmap')}
              </h3>
              <span className="text-xs text-grid-muted">{t('situationAwareness.topRiskNodes')}</span>
            </div>
            <div className="grid grid-cols-4 gap-3">
              {heatmapCells.map((cell) => (
                <button
                  key={cell.id}
                  className="p-3 rounded-lg bg-grid-bg/60 border border-grid-border hover:border-orange-500/40 transition-all hover:scale-105"
                >
                  <div className={`h-3 rounded-full mb-2 ${riskToColor(cell.value)}`} />
                  <div className="text-xs text-grid-text truncate font-medium">{cell.id}</div>
                  <div className="text-xs text-grid-muted">{(cell.value * 100).toFixed(0)}%</div>
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Health Summary */}
          <div className="panel p-5">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-semibold text-grid-text">
                {t('situationAwareness.healthSummary')}
              </h3>
              <Signal className="w-4 h-4 text-orange-400" />
            </div>
            <div className="space-y-3">
              <div className="flex items-center justify-between p-3 rounded-lg bg-grid-bg/40">
                <span className="text-sm text-grid-text">
                  {t('situationAwareness.highRiskNodes')}
                </span>
                <span className="text-lg font-display font-bold text-orange-400">
                  {currentScore?.high_risk_nodes.length ?? 0}
                </span>
              </div>
              <div className="flex items-center justify-between p-3 rounded-lg bg-grid-bg/40">
                <span className="text-sm text-grid-text">
                  {t('situationAwareness.recommendations')}
                </span>
                <span className="text-lg font-display font-bold text-green-400">
                  {currentScore?.recommendations.length ?? 0}
                </span>
              </div>
            </div>

            {currentScore?.recommendations.length ? (
              <div className="mt-4 space-y-2">
                <div className="text-xs text-grid-muted uppercase tracking-wider mb-2">
                  {t('situationAwareness.recommendations')}
                </div>
                {currentScore.recommendations.slice(0, 3).map((rec, i) => (
                  <div
                    key={i}
                    className="p-2 rounded-lg bg-green-500/10 border border-green-500/20 text-xs text-grid-text"
                  >
                    {rec}
                  </div>
                ))}
              </div>
            ) : null}
          </div>

          {/* Service Status */}
          <div className="panel p-4">
            <div className="flex items-center gap-2 text-sm">
              {error ? (
                <>
                  <AlertTriangle className="w-4 h-4 text-orange-400" />
                  <span className="text-orange-400">{error}</span>
                </>
              ) : (
                <>
                  <Gauge className="w-4 h-4 text-green-400" />
                  <span className="text-grid-text">{t('situationAwareness.serviceHealthy')}</span>
                </>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Settings Slide-out Panel */}
      {showSettings && (
        <div className="fixed inset-0 bg-black/60 flex items-end sm:items-center justify-end z-50">
          <div
            className="panel w-full sm:w-96 h-full sm:h-auto sm:max-h-[90vh] overflow-y-auto p-6 sm:mr-6 sm:rounded-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between mb-6">
              <h3 className="text-lg font-display font-bold text-grid-text flex items-center gap-2">
                <Settings className="w-5 h-5 text-orange-400" />
                {t('situationAwareness.alertSettings') || 'Alert Settings'}
              </h3>
              <button
                onClick={() => setShowSettings(false)}
                className="p-2 rounded-lg hover:bg-grid-panel transition-colors"
              >
                <X className="w-5 h-5 text-grid-muted" />
              </button>
            </div>

            <div className="space-y-6">
              <div>
                <div className="flex items-center justify-between text-sm text-grid-text mb-3">
                  <span>{t('situationAwareness.warningThreshold')}</span>
                  <span className="font-mono text-orange-400">
                    {(warningThreshold * 100).toFixed(0)}%
                  </span>
                </div>
                <input
                  type="range"
                  min={0.3}
                  max={0.9}
                  step={0.05}
                  value={warningThreshold}
                  onChange={(event) => setWarningThreshold(Number(event.target.value))}
                  className="w-full"
                />
                <p className="text-xs text-grid-muted mt-2">
                  {t('situationAwareness.warningThresholdDesc') || 'Alert when risk exceeds this level'}
                </p>
              </div>

              <div>
                <div className="flex items-center justify-between text-sm text-grid-text mb-3">
                  <span>{t('situationAwareness.criticalThreshold')}</span>
                  <span className="font-mono text-red-400">
                    {(criticalThreshold * 100).toFixed(0)}%
                  </span>
                </div>
                <input
                  type="range"
                  min={0.5}
                  max={0.95}
                  step={0.05}
                  value={criticalThreshold}
                  onChange={(event) => setCriticalThreshold(Number(event.target.value))}
                  className="w-full"
                />
                <p className="text-xs text-grid-muted mt-2">
                  {t('situationAwareness.criticalThresholdDesc') || 'Critical alert when risk exceeds this level'}
                </p>
              </div>

              <div className="pt-4 border-t border-grid-border">
                <div className="text-xs text-grid-muted mb-3">
                  {t('situationAwareness.alertThresholdsNote')}
                </div>
                <button
                  onClick={() => setShowSettings(false)}
                  className="btn-primary w-full"
                >
                  {t('common.apply') || 'Apply Settings'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default SituationAwareness;
