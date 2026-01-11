// ============================================
// Grid AutoPilot - Service Health Store
// ============================================

import { create } from "zustand";
import type { ServiceHealth, SystemMetrics, Platform } from "../types";
import { healthApi } from "../api/client";

// ============================================
// Service Configuration
// ============================================

export interface ServiceConfig {
  id: string;
  name: string;
  nameZh: string;
  platform: Platform;
  endpoint: string;
  description: string;
  descriptionZh: string;
}

export const serviceConfigs: ServiceConfig[] = [
  // GMCP Services
  {
    id: "data-ingestion",
    name: "Data Ingestion",
    nameZh: "数据接入",
    platform: "gmcp",
    endpoint: "/api/gmcp/data-ingestion",
    description: "Multi-protocol data acquisition from SCADA, PMU, EMS",
    descriptionZh: "多协议数据采集（SCADA、PMU、EMS）",
  },
  {
    id: "time-series",
    name: "Time Series Analysis",
    nameZh: "时序分析",
    platform: "gmcp",
    endpoint: "/api/gmcp/time-series",
    description: "Anomaly detection and pattern recognition",
    descriptionZh: "异常检测与模式识别",
  },
  {
    id: "topology",
    name: "Topology Modeling",
    nameZh: "拓扑建模",
    platform: "gmcp",
    endpoint: "/api/gmcp/topology",
    description: "GNN-based grid topology modeling",
    descriptionZh: "基于GNN的电网拓扑建模",
  },
  {
    id: "knowledge",
    name: "Knowledge Graph",
    nameZh: "知识图谱",
    platform: "gmcp",
    endpoint: "/api/gmcp/knowledge",
    description: "Neo4j-based power system knowledge base",
    descriptionZh: "基于Neo4j的电力知识库",
  },
  {
    id: "consistency",
    name: "Consistency Check",
    nameZh: "图实校验",
    platform: "gmcp",
    endpoint: "/api/gmcp/consistency",
    description: "Model-actual state verification",
    descriptionZh: "模型与实际状态一致性校验",
  },
  // ISDP Services
  {
    id: "llm-engine",
    name: "LLM Engine",
    nameZh: "大模型引擎",
    platform: "isdp",
    endpoint: "/api/isdp/llm",
    description: "Qwen2.5-72B based reasoning engine",
    descriptionZh: "基于Qwen2.5-72B的推理引擎",
  },
  {
    id: "scheduling",
    name: "Scheduling",
    nameZh: "计划编排",
    platform: "isdp",
    endpoint: "/api/isdp/scheduling",
    description: "AI-powered scheduling optimization",
    descriptionZh: "AI驱动的调度优化",
  },
  {
    id: "retrieval",
    name: "Knowledge Retrieval",
    nameZh: "知识检索",
    platform: "isdp",
    endpoint: "/api/isdp/retrieval",
    description: "RAG-based document retrieval",
    descriptionZh: "基于RAG的知识检索",
  },
  {
    id: "risk-check",
    name: "Risk Assessment",
    nameZh: "风险校核",
    platform: "isdp",
    endpoint: "/api/isdp/risk",
    description: "Power flow and contingency analysis",
    descriptionZh: "潮流计算与N-1分析",
  },
  {
    id: "ticket-gen",
    name: "Ticket Generation",
    nameZh: "票据生成",
    platform: "isdp",
    endpoint: "/api/isdp/ticket",
    description: "Automated work order generation",
    descriptionZh: "自动化工单生成",
  },
  // FCDS Services
  {
    id: "alarm-fusion",
    name: "Alarm Fusion",
    nameZh: "告警融合",
    platform: "fcds",
    endpoint: "/api/fcds/alarm",
    description: "Real-time alarm aggregation and CEP",
    descriptionZh: "实时告警聚合与复杂事件处理",
  },
  {
    id: "diagnosis",
    name: "Fault Diagnosis",
    nameZh: "故障诊断",
    platform: "fcds",
    endpoint: "/api/fcds/diagnosis",
    description: "AI-powered fault location and analysis",
    descriptionZh: "AI驱动的故障定位与分析",
  },
  {
    id: "situation",
    name: "Situation Awareness",
    nameZh: "态势感知",
    platform: "fcds",
    endpoint: "/api/fcds/situation",
    description: "ST-GNN based grid state prediction",
    descriptionZh: "基于ST-GNN的电网态势预测",
  },
  {
    id: "decision",
    name: "Decision Making",
    nameZh: "处置决策",
    platform: "fcds",
    endpoint: "/api/fcds/decision",
    description: "MAPPO-based optimal decision",
    descriptionZh: "基于MAPPO的最优决策",
  },
];

// ============================================
// Store Interface
// ============================================

interface ServiceState {
  // Service health data
  services: Map<string, ServiceHealth>;
  loading: boolean;
  error: string | null;
  lastUpdated: string | null;

  // System metrics
  systemMetrics: SystemMetrics | null;

  // Polling
  pollingInterval: ReturnType<typeof setInterval> | null;

  // Actions
  fetchAllHealth: () => Promise<void>;
  fetchServiceHealth: (serviceId: string) => Promise<void>;
  fetchSystemMetrics: () => Promise<void>;
  startPolling: (intervalMs?: number) => void;
  stopPolling: () => void;
  getServicesByPlatform: (platform: Platform) => ServiceHealth[];
  getServiceStatus: (serviceId: string) => ServiceHealth | undefined;
}

// ============================================
// Service Store
// ============================================

export const useServiceStore = create<ServiceState>((set, get) => ({
  // Initial state
  services: new Map(),
  loading: false,
  error: null,
  lastUpdated: null,
  systemMetrics: null,
  pollingInterval: null,

  // Fetch all service health
  fetchAllHealth: async () => {
    set({ loading: true, error: null });
    try {
      const services = await healthApi.getAll();
      const servicesMap = new Map<string, ServiceHealth>();

      services.forEach((service) => {
        servicesMap.set(service.id, service);
      });

      set({
        services: servicesMap,
        loading: false,
        lastUpdated: new Date().toISOString(),
      });
    } catch (error) {
      set({
        loading: false,
        error: error instanceof Error ? error.message : "Failed to fetch health data",
      });
    }
  },

  // Fetch single service health
  fetchServiceHealth: async (serviceId: string) => {
    try {
      const service = await healthApi.getService(serviceId);
      set((state) => {
        const newServices = new Map(state.services);
        newServices.set(serviceId, service);
        return { services: newServices };
      });
    } catch (error) {
      console.error(`Failed to fetch health for ${serviceId}:`, error);
    }
  },

  // Fetch system metrics (computed from services)
  fetchSystemMetrics: async () => {
    try {
      const services = await healthApi.getAll();
      const onlineCount = services.filter((s) => s.status === "online").length;
      const metrics: SystemMetrics = {
        activeAgents: 0,
        pendingTasks: 0,
        completedToday: 0,
        alertCount: 0,
        systemHealth: services.length > 0 ? (onlineCount / services.length) * 100 : 0,
        avgResponseTime: services.reduce((sum, s) => sum + s.responseTime, 0) / services.length || 0,
        servicesOnline: onlineCount,
        servicesTotal: services.length,
      };
      set({ systemMetrics: metrics });
    } catch (error) {
      console.error("Failed to fetch system metrics:", error);
    }
  },

  // Start polling for health updates
  startPolling: (intervalMs = 30000) => {
    const { pollingInterval, fetchAllHealth, fetchSystemMetrics } = get();

    // Clear existing interval
    if (pollingInterval) {
      clearInterval(pollingInterval);
    }

    // Initial fetch
    fetchAllHealth();
    fetchSystemMetrics();

    // Set up polling
    const interval = setInterval(() => {
      fetchAllHealth();
      fetchSystemMetrics();
    }, intervalMs);

    set({ pollingInterval: interval });
  },

  // Stop polling
  stopPolling: () => {
    const { pollingInterval } = get();
    if (pollingInterval) {
      clearInterval(pollingInterval);
      set({ pollingInterval: null });
    }
  },

  // Get services by platform
  getServicesByPlatform: (platform: Platform) => {
    const { services } = get();
    return Array.from(services.values()).filter(
      (service) => service.platform === platform
    );
  },

  // Get single service status
  getServiceStatus: (serviceId: string) => {
    return get().services.get(serviceId);
  },
}));

// ============================================
// Computed Selectors
// ============================================

export const selectOnlineServiceCount = (state: ServiceState): number => {
  return Array.from(state.services.values()).filter(
    (s) => s.status === "online"
  ).length;
};

export const selectTotalServiceCount = (state: ServiceState): number => {
  return state.services.size;
};

export const selectPlatformHealth = (
  state: ServiceState,
  platform: Platform
): { online: number; total: number; health: number } => {
  const platformServices = Array.from(state.services.values()).filter(
    (s) => s.platform === platform
  );
  const online = platformServices.filter((s) => s.status === "online").length;
  const total = platformServices.length;
  const health = total > 0 ? (online / total) * 100 : 0;
  return { online, total, health };
};

export const selectCriticalServices = (state: ServiceState): ServiceHealth[] => {
  return Array.from(state.services.values()).filter(
    (s) => s.status === "offline" || s.errorRate > 5
  );
};
