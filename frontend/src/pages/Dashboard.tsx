// ============================================
// Grid AutoPilot - Dashboard Page
// Electric Control Room v3.0 Design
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
import { AnimatedGrid, DataStream } from "../components/effects";
import type { Platform, ServiceHealth, AlarmSeverity } from "../types";

// ============================================
// Constants
// ============================================

const platformConfig: Record<Platform, { name: string; nameZh: string; icon: React.ElementType; color: string; bgColor: string; glowColor: string }> = {
  gmcp: {
    name: "GMCP",
    nameZh: "数据认知平台",
    icon: Database,
    color: "text-grid-gmcp",
    bgColor: "bg-grid-gmcp/10",
    glowColor: "rgba(0, 255, 208, 0.5)",
  },
  isdp: {
    name: "ISDP",
    nameZh: "智能调度平台",
    icon: Brain,
    color: "text-grid-isdp",
    bgColor: "bg-grid-isdp/10",
    glowColor: "rgba(167, 139, 250, 0.5)",
  },
  fcds: {
    name: "FCDS",
    nameZh: "故障处置系统",
    icon: Shield,
    color: "text-grid-fcds",
    bgColor: "bg-grid-fcds/10",
    glowColor: "rgba(255, 107, 138, 0.5)",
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
      staggerChildren: 0.08,
      delayChildren: 0.1,
    },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 20, scale: 0.98 },
  visible: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: {
      type: "spring",
      stiffness: 300,
      damping: 24,
    }
  },
};

const cardHoverVariants = {
  rest: {
    scale: 1,
    boxShadow: "0 6px 32px rgba(0, 0, 0, 0.32)",
  },
  hover: {
    scale: 1.02,
    boxShadow: "0 12px 45px rgba(0, 0, 0, 0.4), 0 0 50px rgba(0, 240, 255, 0.08)",
    transition: {
      type: "spring",
      stiffness: 400,
      damping: 25,
    }
  },
};

const trendArrowVariants = {
  initial: { opacity: 0, x: 10, y: 10 },
  animate: {
    opacity: 1,
    x: 0,
    y: 0,
    transition: { type: "spring", stiffness: 200 }
  },
  pulse: {
    y: [0, -2, 0],
    transition: {
      duration: 1.5,
      repeat: Infinity,
      ease: "easeInOut",
    }
  }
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
      glowColor: "rgba(0, 255, 145, 0.4)",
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
      glowColor: "rgba(0, 240, 255, 0.4)",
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
      glowColor: "rgba(255, 200, 0, 0.4)",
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
      glowColor: "rgba(0, 255, 145, 0.4)",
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
            initial="rest"
            whileHover="hover"
            className="metric-card-neural group relative"
            style={{
              // @ts-ignore - CSS custom property
              '--card-glow': metric.glowColor,
            }}
          >
            {/* Top gradient glow on hover */}
            <div className={`absolute inset-x-0 top-0 h-24 bg-gradient-to-b ${metric.bgGlow} opacity-0 group-hover:opacity-100 transition-opacity duration-300 rounded-t-2xl`} />

            {/* Subtle scan line effect */}
            <motion.div
              className="absolute inset-0 pointer-events-none overflow-hidden rounded-2xl opacity-0 group-hover:opacity-100 transition-opacity duration-300"
              initial={false}
            >
              <motion.div
                className="absolute left-0 right-0 h-px bg-gradient-to-r from-transparent via-grid-accent/30 to-transparent"
                animate={{ top: ['0%', '100%'] }}
                transition={{ duration: 3, repeat: Infinity, ease: "linear" }}
              />
            </motion.div>

            <div className="relative z-10">
              <div className="flex items-start justify-between mb-4">
                <motion.div
                  className={`p-2.5 rounded-xl ${metric.iconBg} backdrop-blur-sm`}
                  whileHover={{ scale: 1.1, rotate: 5 }}
                  transition={{ type: "spring", stiffness: 300 }}
                >
                  <Icon className={`w-5 h-5 ${metric.iconColor}`} />
                </motion.div>
                {metric.trend !== 0 && (
                  <motion.div
                    variants={trendArrowVariants}
                    initial="initial"
                    animate={["animate", "pulse"]}
                    transition={{ delay: index * 0.1 + 0.3 }}
                    className={`flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-mono font-semibold ${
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
                    className={`font-mono text-4xl font-bold tracking-tight metric-value-glow metric-value-${metric.colorClass}`}
                    style={{
                      textShadow: `0 0 20px ${metric.glowColor}`,
                    }}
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
            whileHover={{
              y: -4,
              boxShadow: `0 16px 50px rgba(0, 0, 0, 0.38), 0 0 60px ${config.glowColor.replace('0.5', '0.15')}`,
            }}
            className={`platform-card platform-card-${platform} group relative overflow-hidden`}
          >
            {/* Animated corner accents */}
            <div className="absolute top-0 left-0 w-8 h-8 border-t-2 border-l-2 rounded-tl-2xl opacity-30 group-hover:opacity-60 transition-opacity"
                 style={{ borderColor: config.glowColor.replace('0.5', '1') }} />
            <div className="absolute bottom-0 right-0 w-8 h-8 border-b-2 border-r-2 rounded-br-2xl opacity-30 group-hover:opacity-60 transition-opacity"
                 style={{ borderColor: config.glowColor.replace('0.5', '1') }} />

            {/* Header */}
            <div className="flex items-center justify-between mb-5 relative z-10">
              <div className="flex items-center gap-3">
                <motion.div
                  className={`p-3 rounded-xl ${config.bgColor} backdrop-blur-sm`}
                  whileHover={{ scale: 1.1, rotate: -5 }}
                  transition={{ type: "spring", stiffness: 300 }}
                >
                  <Icon className={`w-5 h-5 ${config.color}`} />
                </motion.div>
                <div>
                  <h3 className="font-display font-bold text-lg text-grid-text">
                    {config.name}
                  </h3>
                  <p className="text-xs text-grid-muted">{config.nameZh}</p>
                </div>
              </div>
              <Link
                to={`/${platform}`}
                className="p-2.5 rounded-xl text-grid-muted hover:text-grid-text bg-grid-surface/50 hover:bg-grid-panel transition-all duration-200 hover:scale-110"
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
                  className={`text-sm font-mono font-bold ${health >= 90 ? "text-grid-success" : health >= 70 ? "text-grid-warning" : "text-grid-danger"}`}
                  style={{
                    textShadow: health >= 90
                      ? "0 0 10px rgba(0, 255, 145, 0.5)"
                      : health >= 70
                        ? "0 0 10px rgba(255, 200, 0, 0.5)"
                        : "0 0 10px rgba(255, 55, 90, 0.5)"
                  }}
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
                  <motion.span
                    className="w-2 h-2 rounded-full bg-grid-success"
                    animate={{
                      boxShadow: ["0 0 4px rgba(0, 255, 145, 0.5)", "0 0 12px rgba(0, 255, 145, 0.8)", "0 0 4px rgba(0, 255, 145, 0.5)"]
                    }}
                    transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
                  />
                  <span className="font-mono font-bold text-grid-text">{onlineCount}</span>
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

  const getStatusGlow = (status?: string) => {
    switch (status) {
      case "online":
        return "0 0 8px rgba(0, 255, 145, 0.6)";
      case "degraded":
        return "0 0 8px rgba(255, 200, 0, 0.6)";
      case "offline":
        return "0 0 8px rgba(255, 55, 90, 0.6)";
      default:
        return "none";
    }
  };

  return (
    <motion.div variants={itemVariants} className="panel p-5 relative overflow-hidden">
      {/* Subtle background pattern */}
      <div className="absolute inset-0 opacity-[0.02] pointer-events-none">
        <AnimatedGrid opacity={0.02} animate={false} />
      </div>

      <div className="relative z-10">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-display font-bold text-grid-text">
            {language === "zh" ? "服务状态总览" : "Service Status Overview"}
          </h2>
          <div className="flex items-center gap-4 text-xs">
            <div className="flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-grid-success" style={{ boxShadow: "0 0 6px rgba(0, 255, 145, 0.6)" }} />
              <span className="text-grid-muted">Online</span>
            </div>
            <div className="flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-grid-warning" style={{ boxShadow: "0 0 6px rgba(255, 200, 0, 0.6)" }} />
              <span className="text-grid-muted">Degraded</span>
            </div>
            <div className="flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-grid-danger" style={{ boxShadow: "0 0 6px rgba(255, 55, 90, 0.6)" }} />
              <span className="text-grid-muted">Offline</span>
            </div>
          </div>
        </div>

        <div className="space-y-6">
          {(Object.entries(groupedServices) as [Platform, typeof serviceConfigs][]).map(
            ([platform, platformServices], platformIndex) => {
              const config = platformConfig[platform];
              return (
                <motion.div
                  key={platform}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: platformIndex * 0.1 }}
                >
                  <div className="flex items-center gap-2 mb-3">
                    <span className={`text-sm font-semibold ${config.color}`}>
                      {config.name}
                    </span>
                    <span className="text-xs text-grid-muted">
                      {config.nameZh}
                    </span>
                  </div>
                  <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-3">
                    {platformServices.map((service, serviceIndex) => {
                      const status = getServiceStatus(service.id);
                      return (
                        <motion.div
                          key={service.id}
                          initial={{ opacity: 0, y: 10 }}
                          animate={{ opacity: 1, y: 0 }}
                          transition={{ delay: platformIndex * 0.1 + serviceIndex * 0.05 }}
                          whileHover={{
                            scale: 1.03,
                            borderColor: "rgba(0, 240, 255, 0.3)",
                            boxShadow: "0 4px 20px rgba(0, 0, 0, 0.3), 0 0 20px rgba(0, 240, 255, 0.05)"
                          }}
                          className="
                            p-3 rounded-lg bg-grid-panel border border-grid-border
                            transition-all duration-200 cursor-pointer
                          "
                        >
                          <div className="flex items-start justify-between mb-2">
                            <motion.span
                              className={`w-2.5 h-2.5 rounded-full ${getStatusColor(status?.status)}`}
                              style={{ boxShadow: getStatusGlow(status?.status) }}
                              animate={status?.status === "online" ? {
                                boxShadow: ["0 0 4px rgba(0, 255, 145, 0.5)", "0 0 10px rgba(0, 255, 145, 0.8)", "0 0 4px rgba(0, 255, 145, 0.5)"]
                              } : {}}
                              transition={{ duration: 2, repeat: Infinity }}
                            />
                            {status?.responseTime !== undefined && (
                              <span className="text-2xs text-grid-dim font-mono">
                                {status.responseTime}ms
                              </span>
                            )}
                          </div>
                          <p className="text-sm font-medium text-grid-text truncate group-hover:text-grid-accent transition-colors">
                            {language === "zh" ? service.nameZh : service.name}
                          </p>
                          <p className="text-2xs text-grid-muted mt-0.5 truncate font-mono">
                            {status?.uptime !== undefined
                              ? `${(status.uptime / 3600).toFixed(1)}h uptime`
                              : "Checking..."}
                          </p>
                        </motion.div>
                      );
                    })}
                  </div>
                </motion.div>
              );
            }
          )}
        </div>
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
    <motion.div variants={itemVariants} className="panel p-5 relative overflow-hidden">
      {/* Critical alarm glow effect */}
      {alarmCounts.critical > 0 && (
        <motion.div
          className="absolute inset-0 bg-grid-danger/5 pointer-events-none"
          animate={{ opacity: [0.3, 0.6, 0.3] }}
          transition={{ duration: 2, repeat: Infinity }}
        />
      )}

      <div className="relative z-10">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-display font-bold text-grid-text">
            {language === "zh" ? "告警统计" : "Alarm Statistics"}
          </h2>
          <Link
            to="/fcds/alarms"
            className="text-sm text-grid-accent hover:text-grid-accent-bright transition-colors hover:underline"
          >
            {language === "zh" ? "查看全部" : "View All"}
          </Link>
        </div>

        <div className="flex items-center gap-6">
          {/* Pie Chart */}
          <div className="w-32 h-32 flex-shrink-0 relative">
            {/* Glow effect behind chart */}
            <div className="absolute inset-0 rounded-full bg-grid-accent/5 blur-xl" />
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
            ].map(({ key, label }, index) => (
              <motion.div
                key={key}
                initial={{ opacity: 0, x: 10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.05 }}
                className="flex items-center justify-between text-sm"
              >
                <div className="flex items-center gap-2">
                  <span
                    className="w-2.5 h-2.5 rounded-full"
                    style={{
                      backgroundColor: severityColors[key as AlarmSeverity],
                      boxShadow: alarmCounts[key as AlarmSeverity] > 0 ? `0 0 6px ${severityColors[key as AlarmSeverity]}` : 'none'
                    }}
                  />
                  <span className="text-grid-muted">{label}</span>
                </div>
                <span className="font-mono font-semibold text-grid-text">
                  {alarmCounts[key as AlarmSeverity]}
                </span>
              </motion.div>
            ))}
          </div>
        </div>

        {/* Total */}
        <div className="mt-4 pt-4 border-t border-grid-border flex items-center justify-between">
          <span className="text-sm text-grid-muted">
            {language === "zh" ? "活跃告警总数" : "Total Active Alarms"}
          </span>
          <motion.span
            className="text-2xl font-display font-bold text-grid-text"
            key={totalAlarms}
            initial={{ scale: 1.2, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
          >
            {totalAlarms}
          </motion.span>
        </div>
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
    <motion.div variants={itemVariants} className="panel p-5 relative overflow-hidden">
      {/* Subtle grid background */}
      <div className="absolute inset-0 opacity-[0.015] pointer-events-none">
        <AnimatedGrid opacity={0.015} animate={false} />
      </div>

      <div className="relative z-10">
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
                  <stop offset="5%" stopColor="#00e5ff" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="#00e5ff" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="throughputGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#00ff9d" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="#00ff9d" stopOpacity={0} />
                </linearGradient>
                {/* Glow filters */}
                <filter id="latencyGlow" x="-20%" y="-20%" width="140%" height="140%">
                  <feGaussianBlur stdDeviation="2" result="blur" />
                  <feMerge>
                    <feMergeNode in="blur" />
                    <feMergeNode in="SourceGraphic" />
                  </feMerge>
                </filter>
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
                  backgroundColor: "rgba(19, 26, 36, 0.95)",
                  border: "1px solid rgba(0, 240, 255, 0.2)",
                  borderRadius: "12px",
                  backdropFilter: "blur(10px)",
                  boxShadow: "0 10px 40px rgba(0, 0, 0, 0.4)",
                }}
                labelStyle={{ color: "#e8f0f8", fontFamily: "'JetBrains Mono', monospace" }}
                itemStyle={{ fontFamily: "'JetBrains Mono', monospace" }}
              />
              <Area
                type="monotone"
                dataKey="latency"
                stroke="#00e5ff"
                fill="url(#latencyGradient)"
                strokeWidth={2}
                filter="url(#latencyGlow)"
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
      bgColor: "bg-grid-success/10",
    },
    {
      type: "alarm",
      message: language === "zh" ? "检测到220kV主变过载" : "220kV transformer overload detected",
      time: "5 min ago",
      icon: AlertTriangle,
      color: "text-grid-danger",
      bgColor: "bg-grid-danger/10",
    },
    {
      type: "decision",
      message: language === "zh" ? "AI决策建议已生成" : "AI decision recommendation generated",
      time: "12 min ago",
      icon: Brain,
      color: "text-grid-isdp",
      bgColor: "bg-grid-isdp/10",
    },
    {
      type: "data",
      message: language === "zh" ? "拓扑更新已同步" : "Topology update synchronized",
      time: "18 min ago",
      icon: Database,
      color: "text-grid-gmcp",
      bgColor: "bg-grid-gmcp/10",
    },
    {
      type: "task",
      message: language === "zh" ? "票据 #5678 已审批通过" : "Ticket #5678 approved",
      time: "25 min ago",
      icon: CheckCircle,
      color: "text-grid-success",
      bgColor: "bg-grid-success/10",
    },
  ];

  return (
    <motion.div variants={itemVariants} className="panel p-5 relative overflow-hidden">
      {/* Data stream effect */}
      <div className="absolute inset-0 opacity-20 pointer-events-none">
        <DataStream count={4} />
      </div>

      <div className="relative z-10">
        <h2 className="text-lg font-display font-bold text-grid-text mb-4">
          {language === "zh" ? "最近活动" : "Recent Activity"}
        </h2>

        <div className="space-y-3">
          {activities.map((activity, index) => {
            const Icon = activity.icon;
            return (
              <motion.div
                key={index}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.08 }}
                whileHover={{ x: 4, backgroundColor: "rgba(20, 28, 44, 0.5)" }}
                className="flex items-start gap-3 p-2 rounded-lg transition-colors cursor-pointer"
              >
                <motion.div
                  className={`p-1.5 rounded-lg ${activity.bgColor} ${activity.color}`}
                  whileHover={{ scale: 1.1 }}
                >
                  <Icon className="w-3.5 h-3.5" />
                </motion.div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-grid-text truncate">{activity.message}</p>
                  <p className="text-2xs text-grid-muted mt-0.5 font-mono">{activity.time}</p>
                </div>
              </motion.div>
            );
          })}
        </div>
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
    <div className="relative min-h-screen">
      {/* Background Effects Layer */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden">
        {/* Animated Grid - Very subtle */}
        <AnimatedGrid opacity={0.02} animate={true} />

        {/* Data Streams - Subtle binary rain effect */}
        <div className="opacity-30">
          <DataStream count={12} />
        </div>

        {/* Gradient overlays */}
        <div className="absolute inset-0 bg-gradient-to-b from-grid-bg/50 via-transparent to-grid-bg/80" />
        <div className="absolute inset-0 bg-gradient-to-r from-grid-accent/[0.02] via-transparent to-grid-isdp/[0.02]" />

        {/* Top glow */}
        <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[800px] h-[400px] bg-gradient-radial from-grid-accent/[0.08] to-transparent rounded-full blur-3xl" />
      </div>

      {/* Content Layer */}
      <motion.div
        variants={containerVariants}
        initial="hidden"
        animate="visible"
        className="relative z-10 space-y-6"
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
                <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-grid-success shadow-[0_0_10px_rgba(0,255,145,0.5)]" />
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
    </div>
  );
}

export default Dashboard;
