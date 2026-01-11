// ============================================
// Grid AutoPilot - Dashboard Page
// ============================================

import { useMemo } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Activity,
  Zap,
  Server,
  AlertTriangle,
  CheckCircle,
  Clock,
  TrendingUp,
  ArrowUpRight,
  ArrowDownRight,
  Database,
  Brain,
  Shield,
  ExternalLink,
} from "lucide-react";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import {
  useServiceStore,
  serviceConfigs,
  selectPlatformHealth,
  useAlarmStore,
  selectAlarmCountBySeverity,
  useAppStore,
} from "../stores";
import type { Platform, ServiceHealth, AlarmSeverity } from "../types";

// ============================================
// Constants
// ============================================

const platformConfig: Record<Platform, { name: string; nameZh: string; icon: React.ElementType; color: string; bgColor: string }> = {
  gmcp: {
    name: "GMCP",
    nameZh: "数据认知平台",
    icon: Database,
    color: "text-grid-gmcp",
    bgColor: "bg-grid-gmcp/10",
  },
  isdp: {
    name: "ISDP",
    nameZh: "智能调度平台",
    icon: Brain,
    color: "text-grid-isdp",
    bgColor: "bg-grid-isdp/10",
  },
  fcds: {
    name: "FCDS",
    nameZh: "故障处置系统",
    icon: Shield,
    color: "text-grid-fcds",
    bgColor: "bg-grid-fcds/10",
  },
};

const severityColors: Record<AlarmSeverity, string> = {
  critical: "#ff3d5a",
  major: "#ff8c00",
  minor: "#ffb800",
  warning: "#7c8aff",
  info: "#6a7a8a",
};

// ============================================
// Animation Variants
// ============================================

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.05,
    },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0 },
};

// ============================================
// System Health Overview - Neural Design
// ============================================

function SystemHealthOverview() {
  const systemMetrics = useServiceStore((s) => s.systemMetrics);
  const { language } = useAppStore();

  const metrics = [
    {
      label: language === "zh" ? "系统健康度" : "System Health",
      value: systemMetrics?.systemHealth ?? 98.5,
      suffix: "%",
      icon: Activity,
      colorClass: "success",
      bgGlow: "from-grid-success/20 to-grid-success/5",
      iconBg: "bg-grid-success/15",
      iconColor: "text-grid-success",
      trend: 2.3,
    },
    {
      label: language === "zh" ? "活跃服务" : "Active Services",
      value: systemMetrics?.servicesOnline ?? 14,
      suffix: `/${systemMetrics?.servicesTotal ?? 14}`,
      icon: Server,
      colorClass: "accent",
      bgGlow: "from-grid-accent/20 to-grid-accent/5",
      iconBg: "bg-grid-accent/15",
      iconColor: "text-grid-accent",
      trend: 0,
    },
    {
      label: language === "zh" ? "待处理任务" : "Pending Tasks",
      value: systemMetrics?.pendingTasks ?? 23,
      suffix: "",
      icon: Clock,
      colorClass: "warning",
      bgGlow: "from-grid-warning/20 to-grid-warning/5",
      iconBg: "bg-grid-warning/15",
      iconColor: "text-grid-warning",
      trend: -5,
    },
    {
      label: language === "zh" ? "今日完成" : "Completed Today",
      value: systemMetrics?.completedToday ?? 156,
      suffix: "",
      icon: CheckCircle,
      colorClass: "success",
      bgGlow: "from-grid-success/20 to-grid-success/5",
      iconBg: "bg-grid-success/15",
      iconColor: "text-grid-success",
      trend: 12,
    },
  ];

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
      {metrics.map((metric, index) => {
        const Icon = metric.icon;
        return (
          <motion.div
            key={metric.label}
            variants={itemVariants}
            className="metric-card-neural group"
          >
            {/* Top gradient glow on hover */}
            <div className={`absolute inset-x-0 top-0 h-24 bg-gradient-to-b ${metric.bgGlow} opacity-0 group-hover:opacity-100 transition-opacity duration-300 rounded-t-2xl`} />

            <div className="relative z-10">
              <div className="flex items-start justify-between mb-4">
                <div className={`p-2.5 rounded-xl ${metric.iconBg} backdrop-blur-sm`}>
                  <Icon className={`w-5 h-5 ${metric.iconColor}`} />
                </div>
                {metric.trend !== 0 && (
                  <motion.div
                    initial={{ opacity: 0, x: 10 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: index * 0.1 + 0.3 }}
                    className={`flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-medium ${
                      metric.trend > 0
                        ? "bg-grid-success/10 text-grid-success"
                        : "bg-grid-danger/10 text-grid-danger"
                    }`}
                  >
                    {metric.trend > 0 ? (
                      <ArrowUpRight className="w-3.5 h-3.5" />
                    ) : (
                      <ArrowDownRight className="w-3.5 h-3.5" />
                    )}
                    <span>{Math.abs(metric.trend)}%</span>
                  </motion.div>
                )}
              </div>
              <div className="space-y-1">
                <div className="flex items-baseline gap-1.5">
                  <motion.span
                    initial={{ opacity: 0, scale: 0.5 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ delay: index * 0.1 + 0.2, type: "spring", stiffness: 200 }}
                    className={`metric-value-glow metric-value-${metric.colorClass}`}
                  >
                    {metric.value.toLocaleString()}
                  </motion.span>
                  <span className="text-lg text-grid-muted font-medium">{metric.suffix}</span>
                </div>
                <p className="text-sm text-grid-muted">{metric.label}</p>
              </div>
            </div>
          </motion.div>
        );
      })}
    </div>
  );
}

// ============================================
// Platform Health Cards - Neural Design
// ============================================

function PlatformHealthCards() {
  const services = useServiceStore((s) => s.services);
  const { language } = useAppStore();

  const platforms: Platform[] = ["gmcp", "isdp", "fcds"];

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
      {platforms.map((platform, index) => {
        const config = platformConfig[platform];
        const platformServices = Array.from(services.values()).filter(
          (s) => s.platform === platform
        );
        const onlineCount = platformServices.filter((s) => s.status === "online").length;
        const totalCount = serviceConfigs.filter((s) => s.platform === platform).length;
        const health = totalCount > 0 ? (onlineCount / totalCount) * 100 : 0;
        const Icon = config.icon;

        return (
          <motion.div
            key={platform}
            variants={itemVariants}
            className={`platform-card platform-card-${platform} group`}
          >
            {/* Header */}
            <div className="flex items-center justify-between mb-5 relative z-10">
              <div className="flex items-center gap-3">
                <div className={`p-3 rounded-xl ${config.bgColor} backdrop-blur-sm transition-transform duration-300 group-hover:scale-110`}>
                  <Icon className={`w-5 h-5 ${config.color}`} />
                </div>
                <div>
                  <h3 className="font-display font-bold text-lg text-grid-text">
                    {config.name}
                  </h3>
                  <p className="text-xs text-grid-muted">{config.nameZh}</p>
                </div>
              </div>
              <Link
                to={`/${platform}`}
                className="p-2.5 rounded-xl text-grid-muted hover:text-grid-text bg-grid-surface/50 hover:bg-grid-panel transition-all duration-200"
              >
                <ExternalLink className="w-4 h-4" />
              </Link>
            </div>

            {/* Health Progress - Neural Style */}
            <div className="mb-5 relative z-10">
              <div className="flex items-center justify-between mb-2.5">
                <span className="text-sm text-grid-muted">
                  {language === "zh" ? "平台健康度" : "Platform Health"}
                </span>
                <motion.span
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: index * 0.15 + 0.4 }}
                  className={`text-sm font-mono font-semibold ${health >= 90 ? "text-grid-success" : health >= 70 ? "text-grid-warning" : "text-grid-danger"}`}
                >
                  {health.toFixed(1)}%
                </motion.span>
              </div>
              <div className="progress-neural">
                <motion.div
                  initial={{ width: 0 }}
                  animate={{ width: `${health}%` }}
                  transition={{ duration: 1.2, ease: [0.4, 0, 0.2, 1], delay: index * 0.15 }}
                  className={`progress-neural-fill ${health >= 90 ? "progress-neural-fill-success" : health >= 70 ? "progress-neural-fill-warning" : "progress-neural-fill-danger"}`}
                />
              </div>
            </div>

            {/* Service Status - Enhanced */}
            <div className="flex items-center justify-between text-sm relative z-10">
              <span className="text-grid-muted">
                {language === "zh" ? "服务状态" : "Services"}
              </span>
              <div className="flex items-center gap-3">
                <span className="flex items-center gap-1.5">
                  <span className="w-2 h-2 rounded-full bg-grid-success status-pulse-neural text-grid-success" />
                  <span className="font-mono font-semibold text-grid-text">{onlineCount}</span>
                </span>
                <span className="text-grid-dim">/</span>
                <span className="font-mono text-grid-muted">{totalCount}</span>
              </div>
            </div>
          </motion.div>
        );
      })}
    </div>
  );
}

// ============================================
// Service Status Grid
// ============================================

function ServiceStatusGrid() {
  const services = useServiceStore((s) => s.services);
  const loading = useServiceStore((s) => s.loading);
  const { language } = useAppStore();

  // Group services by platform
  const groupedServices = useMemo(() => {
    const groups: Record<Platform, typeof serviceConfigs> = {
      gmcp: [],
      isdp: [],
      fcds: [],
    };

    serviceConfigs.forEach((config) => {
      groups[config.platform].push(config);
    });

    return groups;
  }, []);

  const getServiceStatus = (serviceId: string): ServiceHealth | undefined => {
    return services.get(serviceId);
  };

  const getStatusColor = (status?: string) => {
    switch (status) {
      case "online":
        return "bg-grid-success";
      case "degraded":
        return "bg-grid-warning";
      case "offline":
        return "bg-grid-danger";
      default:
        return "bg-grid-muted";
    }
  };

  return (
    <motion.div variants={itemVariants} className="panel p-5">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-lg font-display font-bold text-grid-text">
          {language === "zh" ? "服务状态总览" : "Service Status Overview"}
        </h2>
        <div className="flex items-center gap-4 text-xs">
          <div className="flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-grid-success" />
            <span className="text-grid-muted">Online</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-grid-warning" />
            <span className="text-grid-muted">Degraded</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-grid-danger" />
            <span className="text-grid-muted">Offline</span>
          </div>
        </div>
      </div>

      <div className="space-y-6">
        {(Object.entries(groupedServices) as [Platform, typeof serviceConfigs][]).map(
          ([platform, platformServices]) => {
            const config = platformConfig[platform];
            return (
              <div key={platform}>
                <div className="flex items-center gap-2 mb-3">
                  <span className={`text-sm font-medium ${config.color}`}>
                    {config.name}
                  </span>
                  <span className="text-xs text-grid-muted">
                    {config.nameZh}
                  </span>
                </div>
                <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-3">
                  {platformServices.map((service) => {
                    const status = getServiceStatus(service.id);
                    return (
                      <div
                        key={service.id}
                        className="
                          p-3 rounded-lg bg-grid-panel border border-grid-border
                          hover:border-grid-border-bright transition-colors
                          group cursor-pointer
                        "
                      >
                        <div className="flex items-start justify-between mb-2">
                          <span
                            className={`
                              w-2.5 h-2.5 rounded-full
                              ${getStatusColor(status?.status)}
                              ${status?.status === "online" ? "animate-pulse" : ""}
                            `}
                          />
                          {status?.responseTime !== undefined && (
                            <span className="text-2xs text-grid-dim">
                              {status.responseTime}ms
                            </span>
                          )}
                        </div>
                        <p className="text-sm font-medium text-grid-text truncate group-hover:text-grid-accent transition-colors">
                          {language === "zh" ? service.nameZh : service.name}
                        </p>
                        <p className="text-2xs text-grid-muted mt-0.5 truncate">
                          {status?.uptime !== undefined
                            ? `${(status.uptime / 3600).toFixed(1)}h uptime`
                            : "Checking..."}
                        </p>
                      </div>
                    );
                  })}
                </div>
              </div>
            );
          }
        )}
      </div>
    </motion.div>
  );
}

// ============================================
// Alarm Statistics
// ============================================

function AlarmStatistics() {
  const alarmCounts = useAlarmStore(selectAlarmCountBySeverity);
  const activeAlarms = useAlarmStore((s) => s.activeAlarms);
  const { language } = useAppStore();

  const chartData = [
    { name: "Critical", value: alarmCounts.critical, color: severityColors.critical },
    { name: "Major", value: alarmCounts.major, color: severityColors.major },
    { name: "Minor", value: alarmCounts.minor, color: severityColors.minor },
    { name: "Warning", value: alarmCounts.warning, color: severityColors.warning },
    { name: "Info", value: alarmCounts.info, color: severityColors.info },
  ].filter((d) => d.value > 0);

  const totalAlarms = Object.values(alarmCounts).reduce((a, b) => a + b, 0);

  return (
    <motion.div variants={itemVariants} className="panel p-5">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-display font-bold text-grid-text">
          {language === "zh" ? "告警统计" : "Alarm Statistics"}
        </h2>
        <Link
          to="/fcds/alarms"
          className="text-sm text-grid-accent hover:text-grid-accent-bright transition-colors"
        >
          {language === "zh" ? "查看全部" : "View All"}
        </Link>
      </div>

      <div className="flex items-center gap-6">
        {/* Pie Chart */}
        <div className="w-32 h-32 flex-shrink-0">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={chartData.length > 0 ? chartData : [{ name: "None", value: 1, color: "#3a4a5a" }]}
                cx="50%"
                cy="50%"
                innerRadius={30}
                outerRadius={50}
                dataKey="value"
                stroke="none"
              >
                {(chartData.length > 0 ? chartData : [{ color: "#3a4a5a" }]).map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Pie>
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Legend */}
        <div className="flex-1 space-y-2">
          {[
            { key: "critical", label: language === "zh" ? "严重" : "Critical" },
            { key: "major", label: language === "zh" ? "重要" : "Major" },
            { key: "minor", label: language === "zh" ? "次要" : "Minor" },
            { key: "warning", label: language === "zh" ? "警告" : "Warning" },
            { key: "info", label: language === "zh" ? "提示" : "Info" },
          ].map(({ key, label }) => (
            <div
              key={key}
              className="flex items-center justify-between text-sm"
            >
              <div className="flex items-center gap-2">
                <span
                  className="w-2.5 h-2.5 rounded-full"
                  style={{ backgroundColor: severityColors[key as AlarmSeverity] }}
                />
                <span className="text-grid-muted">{label}</span>
              </div>
              <span className="font-medium text-grid-text">
                {alarmCounts[key as AlarmSeverity]}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Total */}
      <div className="mt-4 pt-4 border-t border-grid-border flex items-center justify-between">
        <span className="text-sm text-grid-muted">
          {language === "zh" ? "活跃告警总数" : "Total Active Alarms"}
        </span>
        <span className="text-xl font-display font-bold text-grid-text">
          {totalAlarms}
        </span>
      </div>
    </motion.div>
  );
}

// ============================================
// Performance Chart
// ============================================

function PerformanceChart() {
  const { language } = useAppStore();

  // Mock data for the chart
  const data = useMemo(() => {
    const now = Date.now();
    return Array.from({ length: 24 }, (_, i) => ({
      time: new Date(now - (23 - i) * 3600000).toLocaleTimeString("zh-CN", {
        hour: "2-digit",
        minute: "2-digit",
      }),
      latency: 50 + Math.random() * 100,
      throughput: 800 + Math.random() * 400,
    }));
  }, []);

  return (
    <motion.div variants={itemVariants} className="panel p-5">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-display font-bold text-grid-text">
          {language === "zh" ? "系统性能" : "System Performance"}
        </h2>
        <div className="flex items-center gap-4 text-xs">
          <div className="flex items-center gap-1.5">
            <span className="w-3 h-0.5 bg-grid-accent rounded" />
            <span className="text-grid-muted">
              {language === "zh" ? "延迟 (ms)" : "Latency (ms)"}
            </span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-3 h-0.5 bg-grid-success rounded" />
            <span className="text-grid-muted">
              {language === "zh" ? "吞吐量 (req/s)" : "Throughput (req/s)"}
            </span>
          </div>
        </div>
      </div>

      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
            <defs>
              <linearGradient id="latencyGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#00e5ff" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#00e5ff" stopOpacity={0} />
              </linearGradient>
              <linearGradient id="throughputGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#00ff9d" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#00ff9d" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#243040" />
            <XAxis
              dataKey="time"
              tick={{ fill: "#6a7a8a", fontSize: 10 }}
              tickLine={false}
              axisLine={{ stroke: "#243040" }}
            />
            <YAxis
              tick={{ fill: "#6a7a8a", fontSize: 10 }}
              tickLine={false}
              axisLine={{ stroke: "#243040" }}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#131a24",
                border: "1px solid #243040",
                borderRadius: "8px",
              }}
              labelStyle={{ color: "#e8f0f8" }}
            />
            <Area
              type="monotone"
              dataKey="latency"
              stroke="#00e5ff"
              fill="url(#latencyGradient)"
              strokeWidth={2}
            />
            <Area
              type="monotone"
              dataKey="throughput"
              stroke="#00ff9d"
              fill="url(#throughputGradient)"
              strokeWidth={2}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </motion.div>
  );
}

// ============================================
// Recent Activity
// ============================================

function RecentActivity() {
  const { language } = useAppStore();

  const activities = [
    {
      type: "task",
      message: language === "zh" ? "调度任务 #1234 已完成" : "Scheduling task #1234 completed",
      time: "2 min ago",
      icon: CheckCircle,
      color: "text-grid-success",
    },
    {
      type: "alarm",
      message: language === "zh" ? "检测到220kV主变过载" : "220kV transformer overload detected",
      time: "5 min ago",
      icon: AlertTriangle,
      color: "text-grid-danger",
    },
    {
      type: "decision",
      message: language === "zh" ? "AI决策建议已生成" : "AI decision recommendation generated",
      time: "12 min ago",
      icon: Brain,
      color: "text-grid-isdp",
    },
    {
      type: "data",
      message: language === "zh" ? "拓扑更新已同步" : "Topology update synchronized",
      time: "18 min ago",
      icon: Database,
      color: "text-grid-gmcp",
    },
    {
      type: "task",
      message: language === "zh" ? "票据 #5678 已审批通过" : "Ticket #5678 approved",
      time: "25 min ago",
      icon: CheckCircle,
      color: "text-grid-success",
    },
  ];

  return (
    <motion.div variants={itemVariants} className="panel p-5">
      <h2 className="text-lg font-display font-bold text-grid-text mb-4">
        {language === "zh" ? "最近活动" : "Recent Activity"}
      </h2>

      <div className="space-y-4">
        {activities.map((activity, index) => {
          const Icon = activity.icon;
          return (
            <div key={index} className="flex items-start gap-3">
              <div className={`p-1.5 rounded-lg bg-grid-panel ${activity.color}`}>
                <Icon className="w-3.5 h-3.5" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm text-grid-text truncate">{activity.message}</p>
                <p className="text-2xs text-grid-muted mt-0.5">{activity.time}</p>
              </div>
            </div>
          );
        })}
      </div>
    </motion.div>
  );
}

// ============================================
// Dashboard Page - Neural Grid Command Center
// ============================================

export function Dashboard() {
  const { language } = useAppStore();

  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="space-y-6"
    >
      {/* Page Header - Neural Design */}
      <div className="flex items-center justify-between">
        <div>
          <motion.h1
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className="text-3xl font-display font-bold text-grid-text tracking-tight"
          >
            {language === "zh" ? "控制台" : "Dashboard"}
          </motion.h1>
          <motion.p
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.1 }}
            className="text-sm text-grid-muted mt-1.5"
          >
            {language === "zh"
              ? "电网自主巡航系统实时监控"
              : "Real-time monitoring for Grid AutoPilot"}
          </motion.p>
        </div>
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.2 }}
          className="flex items-center gap-2"
        >
          <div className="flex items-center gap-2.5 px-4 py-2 bg-grid-success/10 border border-grid-success/25 rounded-xl backdrop-blur-sm">
            <span className="relative flex h-2.5 w-2.5">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-grid-success opacity-60" />
              <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-grid-success shadow-[0_0_10px_rgba(16,255,176,0.5)]" />
            </span>
            <span className="text-sm font-semibold text-grid-success">
              {language === "zh" ? "系统正常" : "System Normal"}
            </span>
          </div>
        </motion.div>
      </div>

      {/* System Health Overview */}
      <SystemHealthOverview />

      {/* Platform Health Cards */}
      <PlatformHealthCards />

      {/* Main Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left column - Performance Chart */}
        <div className="lg:col-span-2">
          <PerformanceChart />
        </div>

        {/* Right column - Alarm Statistics */}
        <div>
          <AlarmStatistics />
        </div>
      </div>

      {/* Service Status Grid and Recent Activity */}
      <div className="grid grid-cols-1 xl:grid-cols-4 gap-6">
        <div className="xl:col-span-3">
          <ServiceStatusGrid />
        </div>
        <div className="xl:col-span-1">
          <RecentActivity />
        </div>
      </div>
    </motion.div>
  );
}

export default Dashboard;
