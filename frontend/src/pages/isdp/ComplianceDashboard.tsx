import { useEffect, useState } from "react";
import { ShieldCheck, Star, AlertTriangle, MessageSquare } from "lucide-react";
import { feedbackApi, FeedbackRecord, FeedbackSummary } from "../../services/feedbackApi";

const metricCards = [
  { id: "total", label: "反馈总量", icon: ShieldCheck, color: "text-grid-accent" },
  { id: "ratingsAvg", label: "平均评分", icon: Star, color: "text-grid-warning" },
  { id: "correctionRate", label: "修正率", icon: MessageSquare, color: "text-grid-info" },
  { id: "rejectionRate", label: "拒绝率", icon: AlertTriangle, color: "text-grid-danger" },
];

export function ComplianceDashboard() {
  const [summary, setSummary] = useState<FeedbackSummary>({
    total: 0,
    ratingsAvg: 0,
    correctionRate: 0,
    rejectionRate: 0,
  });
  const [recent, setRecent] = useState<FeedbackRecord[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const [summaryData, recentData] = await Promise.all([
          feedbackApi.getSummary(),
          feedbackApi.getRecent(25),
        ]);
        setSummary(summaryData);
        setRecent(recentData);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="p-3 rounded-xl bg-grid-accent/10">
          <ShieldCheck className="w-5 h-5 text-grid-accent" />
        </div>
        <div>
          <h1 className="font-display text-xl text-grid-text">合规反馈看板</h1>
          <p className="text-sm text-grid-muted">
            聚合用户反馈与合规指标，监控智能体输出质量
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        {metricCards.map((card) => {
          const Icon = card.icon;
          const value = summary[card.id as keyof FeedbackSummary];
          const displayValue =
            card.id === "ratingsAvg"
              ? value.toFixed(1)
              : card.id.endsWith("Rate")
              ? `${(value * 100).toFixed(1)}%`
              : value.toLocaleString();

          return (
            <div key={card.id} className="panel p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs text-grid-muted">{card.label}</span>
                <Icon className={`w-4 h-4 ${card.color}`} />
              </div>
              <div className="mt-3 text-2xl font-display font-bold text-grid-text">
                {displayValue}
              </div>
              <p className="mt-1 text-xs text-grid-muted">最近30天汇总</p>
            </div>
          );
        })}
      </div>

      <div className="panel p-4">
        <div className="flex items-center justify-between mb-3">
          <h2 className="font-display text-base text-grid-text">最新反馈记录</h2>
          <span className="text-xs text-grid-muted">
            {loading ? "加载中..." : `共 ${recent.length} 条`}
          </span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead className="text-grid-muted border-b border-grid-border">
              <tr>
                <th className="text-left py-2 pr-2">时间</th>
                <th className="text-left py-2 pr-2">类型</th>
                <th className="text-left py-2 pr-2">评分/原因</th>
                <th className="text-left py-2">会话</th>
              </tr>
            </thead>
            <tbody>
              {recent.map((item) => (
                <tr key={item.feedback_id} className="border-b border-grid-border/40">
                  <td className="py-2 pr-2 text-grid-muted">
                    {new Date(item.timestamp).toLocaleString("zh-CN")}
                  </td>
                  <td className="py-2 pr-2 text-grid-text">{item.feedback_type}</td>
                  <td className="py-2 pr-2 text-grid-text">
                    {item.rating
                      ? `${item.rating.stars}星`
                      : item.rejection?.reason || item.correction?.user_correction || "-"}
                  </td>
                  <td className="py-2 text-grid-muted">{item.session_id}</td>
                </tr>
              ))}
              {!recent.length && !loading && (
                <tr>
                  <td colSpan={4} className="py-4 text-center text-grid-muted">
                    暂无反馈记录
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
