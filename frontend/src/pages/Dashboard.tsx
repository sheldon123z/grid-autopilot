// ============================================
// Grid AutoPilot - Dashboard Page
// Electric Control Room v3.0 Design
// Mobile-Responsive Version
// ============================================

import { useMemo } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { useMobile } from "../hooks/useMobile";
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
  const { isMobile } = useMobile();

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
    <div className={`grid gap-3 ${isMobile ? 'grid-cols-2' : 'grid-cols-2 md:grid-cols-4 gap-4 lg:gap-5'}`}>
      {metrics.map((metric, index) => {
        const Icon = metric.icon;
        return (
          <motion.div
            key={metric.label}
            variants={itemVariants}
            initial="rest"
            whileHover={isMobile ? undefined : "hover"}
            whileTap={isMobile ? { scale: 0.98 } : undefined}
            className="metric-card-neural group relative"
            style={{
              // @ts-ignore - CSS custom property
              '--card-glow': metric.glowColor,
            }}
          >
            {/* Top gradient glow on hover - desktop only */}
            {!isMobile && (
              <div className={`absolute inset-x-0 top-0 h-24 bg-gradient-to-b ${metric.bgGlow} opacity-0 group-hover:opacity-100 transition-opacity duration-300 rounded-t-2xl`} />
            )}

            {/* Subtle scan line effect - desktop only */}
            {!isMobile && (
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
            )}

            <div className="relative z-10">
              <div className={`flex items-start justify-between ${isMobile ? 'mb-2' : 'mb-4'}`}>
                <motion.div
                  className={`${isMobile ? 'p-1.5' : 'p-2.5'} rounded-xl ${metric.iconBg} backdrop-blur-sm`}
                  whileHover={isMobile ? undefined : { scale: 1.1, rotate: 5 }}
                  transition={{ type: "spring", stiffness: 300 }}
                >
                  <Icon className={`${isMobile ? 'w-4 h-4' : 'w-5 h-5'} ${metric.iconColor}`} />
                </motion.div>
                {metric.trend !== 0 && (
                  <motion.div
                    variants={trendArrowVariants}
                    initial="initial"
                    animate={["animate", "pulse"]}
                    transition={{ delay: index * 0.1 + 0.3 }}
                    className={`flex items-center gap-0.5 px-1.5 py-0.5 rounded-lg font-mono font-semibold ${
                      isMobile ? 'text-2xs' : 'text-xs'
                    } ${
                      metric.trend > 0
                        ? "bg-grid-success/10 text-grid-success"
                        : "bg-grid-danger/10 text-grid-danger"
                    }`}
                  >
                    {metric.trend > 0 ? (
                      <ArrowUpRight className={isMobile ? 'w-2.5 h-2.5' : 'w-3.5 h-3.5'} />
                    ) : (
                      <ArrowDownRight className={isMobile ? 'w-2.5 h-2.5' : 'w-3.5 h-3.5'} />
                    )}
                    <span>{Math.abs(metric.trend)}%</span>
                  </motion.div>
                )}
              </div>
              <div className="space-y-0.5">
                <div className="flex items-baseline gap-1">
                  <motion.span
                    initial={{ opacity: 0, scale: 0.5 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ delay: index * 0.1 + 0.2, type: "spring", stiffness: 200 }}
                    className={`font-mono font-bold tracking-tight metric-value-glow metric-value-${metric.colorClass} ${
                      isMobile ? 'text-xl' : 'text-2xl lg:text-4xl'
                    }`}
                    style={{
                      textShadow: `0 0 20px ${metric.glowColor}`,
                    }}
                  >
                    {metric.value.toLocaleString()}
                  </motion.span>
                  <span className={`text-grid-muted font-medium ${isMobile ? 'text-xs' : 'text-sm lg:text-lg'}`}>{metric.suffix}</span>
                </div>
                <p className={`text-grid-muted ${isMobile ? 'text-2xs' : 'text-xs lg:text-sm'}`}>{metric.label}</p>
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
  const { isMobile } = useMobile();

  const platforms: Platform[] = ["gmcp", "isdp", "fcds"];

  return (
    <div className={`grid gap-3 ${isMobile ? 'grid-cols-1' : 'grid-cols-1 md:grid-cols-3 gap-4 lg:gap-5'}`}>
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
            whileHover={isMobile ? undefined : {
              y: -4,
              boxShadow: `0 16px 50px rgba(0, 0, 0, 0.38), 0 0 60px ${config.glowColor.replace('0.5', '0.15')}`,
            }}
            whileTap={isMobile ? { scale: 0.98 } : undefined}
            className={`platform-card platform-card-${platform} group relative overflow-hidden`}
          >
            {/* Animated corner accents - desktop only */}
            {!isMobile && (
              <>
                <div className="absolute top-0 left-0 w-8 h-8 border-t-2 border-l-2 rounded-tl-2xl opacity-30 group-hover:opacity-60 transition-opacity"
                     style={{ borderColor: config.glowColor.replace('0.5', '1') }} />
                <div className="absolute bottom-0 right-0 w-8 h-8 border-b-2 border-r-2 rounded-br-2xl opacity-30 group-hover:opacity-60 transition-opacity"
                     style={{ borderColor: config.glowColor.replace('0.5', '1') }} />
              </>
            )}

            {/* Header */}
            <div className={`flex items-center justify-between relative z-10 ${isMobile ? 'mb-3' : 'mb-5'}`}>
              <div className="flex items-center gap-2.5">
                <motion.div
                  className={`${isMobile ? 'p-2' : 'p-3'} rounded-xl ${config.bgColor} backdrop-blur-sm`}
                  whileHover={isMobile ? undefined : { scale: 1.1, rotate: -5 }}
                  transition={{ type: "spring", stiffness: 300 }}
                >
                  <Icon className={`${isMobile ? 'w-4 h-4' : 'w-5 h-5'} ${config.color}`} />
                </motion.div>
                <div>
                  <h3 className={`font-display font-bold text-grid-text ${isMobile ? 'text-base' : 'text-lg'}`}>
                    {config.name}
                  </h3>
                  <p className={`text-grid-muted ${isMobile ? 'text-2xs' : 'text-xs'}`}>{config.nameZh}</p>
                </div>
              </div>
              <Link
                to={`/${platform}`}
                className={`rounded-xl text-grid-muted active:text-grid-text bg-grid-surface/50 active:bg-grid-panel transition-all duration-200 ${
                  isMobile ? 'p-2' : 'p-2.5 hover:text-grid-text hover:bg-grid-panel hover:scale-110'
                }`}
              >
                <ExternalLink className={isMobile ? 'w-3.5 h-3.5' : 'w-4 h-4'} />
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
  const { isMobile, isTablet } = useMobile();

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
    <motion.div variants={itemVariants} className={`panel relative overflow-hidden ${isMobile ? 'p-3' : 'p-5'}`}>
      {/* Subtle background pattern - desktop only */}
      {!isMobile && (
        <div className="absolute inset-0 opacity-[0.02] pointer-events-none">
          <AnimatedGrid opacity={0.02} animate={false} />
        </div>
      )}

      <div className="relative z-10">
        <div className={`flex ${isMobile ? 'flex-col gap-2' : 'items-center justify-between'} mb-4 ${!isMobile && 'mb-6'}`}>
          <h2 className={`font-display font-bold text-grid-text ${isMobile ? 'text-sm' : 'text-lg'}`}>
            {language === "zh" ? "服务状态总览" : "Service Status Overview"}
          </h2>
          <div className={`flex items-center ${isMobile ? 'gap-2 text-2xs' : 'gap-4 text-xs'}`}>
            <div className="flex items-center gap-1">
              <span className={`${isMobile ? 'w-1.5 h-1.5' : 'w-2 h-2'} rounded-full bg-grid-success`} style={{ boxShadow: "0 0 6px rgba(0, 255, 145, 0.6)" }} />
              <span className="text-grid-muted">Online</span>
            </div>
            <div className="flex items-center gap-1">
              <span className={`${isMobile ? 'w-1.5 h-1.5' : 'w-2 h-2'} rounded-full bg-grid-warning`} style={{ boxShadow: "0 0 6px rgba(255, 200, 0, 0.6)" }} />
              <span className="text-grid-muted">Degraded</span>
            </div>
            <div className="flex items-center gap-1">
              <span className={`${isMobile ? 'w-1.5 h-1.5' : 'w-2 h-2'} rounded-full bg-grid-danger`} style={{ boxShadow: "0 0 6px rgba(255, 55, 90, 0.6)" }} />
              <span className="text-grid-muted">Offline</span>
            </div>
          </div>
        </div>

        <div className={isMobile ? 'space-y-4' : 'space-y-6'}>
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
                  <div className={`flex items-center gap-2 ${isMobile ? 'mb-2' : 'mb-3'}`}>
                    <span className={`${isMobile ? 'text-xs' : 'text-sm'} font-semibold ${config.color}`}>
                      {config.name}
                    </span>
                    <span className={`${isMobile ? 'text-2xs' : 'text-xs'} text-grid-muted`}>
                      {config.nameZh}
                    </span>
                  </div>
                  <div className={`grid gap-2 ${isMobile ? 'grid-cols-2' : 'grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-3'}`}>
                    {platformServices.map((service, serviceIndex) => {
                      const status = getServiceStatus(service.id);
                      return (
                        <motion.div
                          key={service.id}
                          initial={{ opacity: 0, y: 10 }}
                          animate={{ opacity: 1, y: 0 }}
                          transition={{ delay: platformIndex * 0.1 + serviceIndex * 0.05 }}
                          whileHover={isMobile ? undefined : {
                            scale: 1.03,
                            borderColor: "rgba(0, 240, 255, 0.3)",
                            boxShadow: "0 4px 20px rgba(0, 0, 0, 0.3), 0 0 20px rgba(0, 240, 255, 0.05)"
                          }}
                          whileTap={isMobile ? { scale: 0.97 } : undefined}
                          className={`
                            rounded-lg bg-grid-panel border border-grid-border
                            transition-all duration-200 cursor-pointer
                            ${isMobile ? 'p-2' : 'p-3'}
                          `}
                        >
                          <div className={`flex items-start justify-between ${isMobile ? 'mb-1' : 'mb-2'}`}>
                            <motion.span
                              className={`${isMobile ? 'w-2 h-2' : 'w-2.5 h-2.5'} rounded-full ${getStatusColor(status?.status)}`}
                              style={{ boxShadow: getStatusGlow(status?.status) }}
                              animate={status?.status === "online" ? {
                                boxShadow: ["0 0 4px rgba(0, 255, 145, 0.5)", "0 0 10px rgba(0, 255, 145, 0.8)", "0 0 4px rgba(0, 255, 145, 0.5)"]
                              } : {}}
                              transition={{ duration: 2, repeat: Infinity }}
                            />
                            {status?.responseTime !== undefined && (
                              <span className={`text-grid-dim font-mono ${isMobile ? 'text-3xs' : 'text-2xs'}`}>
                                {status.responseTime}ms
                              </span>
                            )}
                          </div>
                          <p className={`font-medium text-grid-text truncate transition-colors ${isMobile ? 'text-xs' : 'text-sm group-hover:text-grid-accent'}`}>
                            {language === "zh" ? service.nameZh : service.name}
                          </p>
                          <p className={`text-grid-muted mt-0.5 truncate font-mono ${isMobile ? 'text-3xs' : 'text-2xs'}`}>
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
  const { isMobile } = useMobile();

  const chartData = [
    { name: "Critical", value: alarmCounts.critical, color: severityColors.critical },
    { name: "Major", value: alarmCounts.major, color: severityColors.major },
    { name: "Minor", value: alarmCounts.minor, color: severityColors.minor },
    { name: "Warning", value: alarmCounts.warning, color: severityColors.warning },
    { name: "Info", value: alarmCounts.info, color: severityColors.info },
  ].filter((d) => d.value > 0);

  const totalAlarms = Object.values(alarmCounts).reduce((a, b) => a + b, 0);

  return (
    <motion.div variants={itemVariants} className={`panel relative overflow-hidden ${isMobile ? 'p-3' : 'p-5'}`}>
      {/* Critical alarm glow effect */}
      {alarmCounts.critical > 0 && (
        <motion.div
          className="absolute inset-0 bg-grid-danger/5 pointer-events-none"
          animate={{ opacity: [0.3, 0.6, 0.3] }}
          transition={{ duration: 2, repeat: Infinity }}
        />
      )}

      <div className="relative z-10">
        <div className={`flex items-center justify-between ${isMobile ? 'mb-3' : 'mb-4'}`}>
          <h2 className={`font-display font-bold text-grid-text ${isMobile ? 'text-sm' : 'text-lg'}`}>
            {language === "zh" ? "告警统计" : "Alarm Statistics"}
          </h2>
          <Link
            to="/fcds/alarms"
            className={`text-grid-accent active:text-grid-accent-bright transition-colors ${isMobile ? 'text-xs' : 'text-sm hover:text-grid-accent-bright hover:underline'}`}
          >
            {language === "zh" ? "查看全部" : "View All"}
          </Link>
        </div>

        <div className={`flex items-center ${isMobile ? 'gap-3' : 'gap-6'}`}>
          {/* Pie Chart - smaller on mobile */}
          <div className={`flex-shrink-0 relative ${isMobile ? 'w-20 h-20' : 'w-32 h-32'}`}>
            {/* Glow effect behind chart - desktop only */}
            {!isMobile && <div className="absolute inset-0 rounded-full bg-grid-accent/5 blur-xl" />}
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={chartData.length > 0 ? chartData : [{ name: "None", value: 1, color: "#3a4a5a" }]}
                  cx="50%"
                  cy="50%"
                  innerRadius={isMobile ? 18 : 30}
                  outerRadius={isMobile ? 32 : 50}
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
          <div className={`flex-1 ${isMobile ? 'space-y-1' : 'space-y-2'}`}>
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
                className={`flex items-center justify-between ${isMobile ? 'text-xs' : 'text-sm'}`}
              >
                <div className={`flex items-center ${isMobile ? 'gap-1.5' : 'gap-2'}`}>
                  <span
                    className={`rounded-full ${isMobile ? 'w-2 h-2' : 'w-2.5 h-2.5'}`}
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
        <div className={`border-t border-grid-border flex items-center justify-between ${isMobile ? 'mt-3 pt-3' : 'mt-4 pt-4'}`}>
          <span className={`text-grid-muted ${isMobile ? 'text-xs' : 'text-sm'}`}>
            {language === "zh" ? "活跃告警总数" : "Total Active Alarms"}
          </span>
          <motion.span
            className={`font-display font-bold text-grid-text ${isMobile ? 'text-lg' : 'text-2xl'}`}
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
  const { isMobile, isTablet } = useMobile();

  // Mock data for the chart - fewer points on mobile
  const data = useMemo(() => {
    const now = Date.now();
    const pointCount = isMobile ? 12 : 24;
    const hourStep = isMobile ? 2 : 1;
    return Array.from({ length: pointCount }, (_, i) => ({
      time: new Date(now - (pointCount - 1 - i) * hourStep * 3600000).toLocaleTimeString("zh-CN", {
        hour: "2-digit",
        minute: "2-digit",
      }),
      latency: 50 + Math.random() * 100,
      throughput: 800 + Math.random() * 400,
    }));
  }, [isMobile]);

  // Responsive chart height
  const chartHeight = isMobile ? 180 : isTablet ? 220 : 256;

  return (
    <motion.div variants={itemVariants} className={`panel relative overflow-hidden ${isMobile ? 'p-3' : 'p-5'}`}>
      {/* Subtle grid background - desktop only */}
      {!isMobile && (
        <div className="absolute inset-0 opacity-[0.015] pointer-events-none">
          <AnimatedGrid opacity={0.015} animate={false} />
        </div>
      )}

      <div className="relative z-10">
        <div className={`flex ${isMobile ? 'flex-col gap-2' : 'items-center justify-between'} mb-3`}>
          <h2 className={`font-display font-bold text-grid-text ${isMobile ? 'text-sm' : 'text-lg'}`}>
            {language === "zh" ? "系统性能" : "System Performance"}
          </h2>
          <div className={`flex items-center gap-3 ${isMobile ? 'text-2xs' : 'text-xs'}`}>
            <div className="flex items-center gap-1.5">
              <span className="w-2.5 h-0.5 bg-grid-accent rounded" />
              <span className="text-grid-muted">
                {language === "zh" ? "延迟" : "Latency"}
              </span>
            </div>
            <div className="flex items-center gap-1.5">
              <span className="w-2.5 h-0.5 bg-grid-success rounded" />
              <span className="text-grid-muted">
                {language === "zh" ? "吞吐量" : "Throughput"}
              </span>
            </div>
          </div>
        </div>

        <div style={{ height: chartHeight }}>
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
  const { isMobile } = useMobile();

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
    <motion.div variants={itemVariants} className={`panel relative overflow-hidden ${isMobile ? 'p-3' : 'p-5'}`}>
      {/* Data stream effect - reduced on mobile */}
      <div className={`absolute inset-0 pointer-events-none ${isMobile ? 'opacity-10' : 'opacity-20'}`}>
        <DataStream count={isMobile ? 2 : 4} />
      </div>

      <div className="relative z-10">
        <h2 className={`font-display font-bold text-grid-text ${isMobile ? 'text-sm mb-3' : 'text-lg mb-4'}`}>
          {language === "zh" ? "最近活动" : "Recent Activity"}
        </h2>

        <div className={isMobile ? 'space-y-2' : 'space-y-3'}>
          {activities.map((activity, index) => {
            const Icon = activity.icon;
            return (
              <motion.div
                key={index}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.08 }}
                whileHover={isMobile ? undefined : { x: 4, backgroundColor: "rgba(20, 28, 44, 0.5)" }}
                whileTap={isMobile ? { scale: 0.98, backgroundColor: "rgba(20, 28, 44, 0.5)" } : undefined}
                className={`flex items-start gap-2.5 rounded-lg transition-colors cursor-pointer ${isMobile ? 'p-1.5' : 'p-2 gap-3'}`}
              >
                <motion.div
                  className={`rounded-lg ${activity.bgColor} ${activity.color} ${isMobile ? 'p-1' : 'p-1.5'}`}
                  whileHover={isMobile ? undefined : { scale: 1.1 }}
                >
                  <Icon className={isMobile ? 'w-3 h-3' : 'w-3.5 h-3.5'} />
                </motion.div>
                <div className="flex-1 min-w-0">
                  <p className={`text-grid-text truncate ${isMobile ? 'text-xs' : 'text-sm'}`}>{activity.message}</p>
                  <p className={`text-grid-muted mt-0.5 font-mono ${isMobile ? 'text-3xs' : 'text-2xs'}`}>{activity.time}</p>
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
  const { isMobile, isTablet } = useMobile();

  return (
    <div className="relative min-h-screen">
      {/* Background Effects Layer - Simplified on mobile for performance */}
      {!isMobile && (
        <div className="fixed inset-0 pointer-events-none overflow-hidden">
          {/* Animated Grid - Very subtle */}
          <AnimatedGrid opacity={0.02} animate={true} />

          {/* Data Streams - Subtle binary rain effect */}
          <div className="opacity-30">
            <DataStream count={isTablet ? 6 : 12} />
          </div>

          {/* Gradient overlays */}
          <div className="absolute inset-0 bg-gradient-to-b from-grid-bg/50 via-transparent to-grid-bg/80" />
          <div className="absolute inset-0 bg-gradient-to-r from-grid-accent/[0.02] via-transparent to-grid-isdp/[0.02]" />

          {/* Top glow */}
          <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[800px] h-[400px] bg-gradient-radial from-grid-accent/[0.08] to-transparent rounded-full blur-3xl" />
        </div>
      )}

      {/* Content Layer */}
      <motion.div
        variants={containerVariants}
        initial="hidden"
        animate="visible"
        className={`relative z-10 ${isMobile ? 'space-y-4' : 'space-y-6'}`}
      >
        {/* Page Header - Neural Design */}
        <div className={`flex ${isMobile ? 'flex-col gap-3' : 'items-center justify-between'}`}>
          <div>
            <motion.h1
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              className={`font-display font-bold text-grid-text tracking-tight ${
                isMobile ? 'text-xl' : 'text-2xl lg:text-3xl'
              }`}
            >
              {language === "zh" ? "控制台" : "Dashboard"}
            </motion.h1>
            <motion.p
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.1 }}
              className={`text-grid-muted mt-1 ${isMobile ? 'text-xs' : 'text-sm'}`}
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
            <div className={`flex items-center gap-2 bg-grid-success/10 border border-grid-success/25 rounded-xl backdrop-blur-sm ${
              isMobile ? 'px-3 py-1.5' : 'px-4 py-2'
            }`}>
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-grid-success opacity-60" />
                <span className="relative inline-flex rounded-full h-2 w-2 bg-grid-success shadow-[0_0_10px_rgba(0,255,145,0.5)]" />
              </span>
              <span className={`font-semibold text-grid-success ${isMobile ? 'text-xs' : 'text-sm'}`}>
                {language === "zh" ? "系统正常" : "System Normal"}
              </span>
            </div>
          </motion.div>
        </div>

        {/* System Health Overview */}
        <SystemHealthOverview />

        {/* Platform Health Cards */}
        <PlatformHealthCards />

        {/* Main Grid - Stack on mobile */}
        <div className={`grid gap-4 ${isMobile ? 'grid-cols-1' : 'grid-cols-1 lg:grid-cols-3 gap-6'}`}>
          {/* Left column - Performance Chart */}
          <div className={isMobile ? '' : 'lg:col-span-2'}>
            <PerformanceChart />
          </div>

          {/* Right column - Alarm Statistics */}
          <div>
            <AlarmStatistics />
          </div>
        </div>

        {/* Service Status Grid and Recent Activity - Stack on mobile/tablet */}
        <div className={`grid gap-4 ${isMobile || isTablet ? 'grid-cols-1' : 'grid-cols-1 xl:grid-cols-4 gap-6'}`}>
          <div className={isMobile || isTablet ? '' : 'xl:col-span-3'}>
            <ServiceStatusGrid />
          </div>
          <div className={isMobile || isTablet ? '' : 'xl:col-span-1'}>
            <RecentActivity />
          </div>
        </div>
      </motion.div>
    </div>
  );
}

export default Dashboard;
