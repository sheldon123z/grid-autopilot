/**
 * Service Availability Configuration
 *
 * Marks which backend services are implemented and available.
 * This helps prevent hallucinated API calls to unimplemented services.
 */

export interface ServiceConfig {
  name: string;
  implemented: boolean;
  description: string;
  baseUrl?: string;
  note?: string;
}

/**
 * Service Implementation Status
 * Update this as backend services are implemented
 */
export const SERVICE_STATUS: Record<string, ServiceConfig> = {
  // ✅ Implemented Services
  userManagement: {
    name: 'User Management',
    implemented: true,
    description: 'User, role, permission, and organization management',
  },

  authentication: {
    name: 'Authentication',
    implemented: true,
    description: 'JWT authentication, login, logout, token refresh',
  },

  isdpLLM: {
    name: 'ISDP LLM Engine',
    implemented: true,
    description: 'LLM provider management, chat completions, Ollama integration',
  },

  isdpChat: {
    name: 'ISDP Chat Service',
    implemented: true,
    description: 'Chat sessions, messages, file uploads',
  },

  isdpAgent: {
    name: 'ISDP Agent Service',
    implemented: true,
    description: 'Agent execution, sessions, and management',
  },

  modelForge: {
    name: 'Model Forge',
    implemented: true,
    description: '3D model generation service',
  },

  // ❌ Not Implemented Services
  isdpScheduling: {
    name: 'ISDP Scheduling',
    implemented: false,
    description: 'Scheduling plan generation and validation',
    note: 'Backend service exists but endpoints may be incomplete',
  },

  isdpRetrieval: {
    name: 'ISDP Retrieval/RAG',
    implemented: false,
    description: 'Knowledge retrieval and RAG capabilities',
  },

  isdpRisk: {
    name: 'ISDP Risk Check',
    implemented: false,
    description: 'Risk assessment, power flow, contingency analysis',
  },

  isdpTicket: {
    name: 'ISDP Ticket Generation',
    implemented: false,
    description: 'Operation ticket generation and validation',
  },

  gmcpDataIngestion: {
    name: 'GMCP Data Ingestion',
    implemented: false,
    description: 'Multi-source data ingestion (SCADA, PMU, etc.)',
    note: 'Service directory exists but API not implemented',
  },

  gmcpTimeSeries: {
    name: 'GMCP Time Series',
    implemented: false,
    description: 'Time series analysis, anomaly detection, feature extraction',
    note: 'Service directory exists but API not implemented',
  },

  gmcpTopology: {
    name: 'GMCP Topology',
    implemented: false,
    description: 'Grid topology analysis and modeling',
    note: 'Service directory exists but API not implemented',
  },

  gmcpKnowledge: {
    name: 'GMCP Knowledge Graph',
    implemented: false,
    description: 'Knowledge graph entity and relation management',
    note: 'Service directory exists but API not implemented',
  },

  gmcpConsistency: {
    name: 'GMCP Consistency Check',
    implemented: false,
    description: 'Topology vs real-time state consistency validation',
    note: 'Service directory exists but API not implemented',
  },

  gmcpDigitalTwin: {
    name: 'GMCP Digital Twin',
    implemented: false,
    description: 'Digital twin visualization and simulation',
    note: 'Service directory exists but API not implemented',
  },

  fcdsAlarmFusion: {
    name: 'FCDS Alarm Fusion',
    implemented: false,
    description: 'Multi-source alarm aggregation and correlation',
    note: 'Service directory exists but API not implemented',
  },

  fcdsDiagnosis: {
    name: 'FCDS Fault Diagnosis',
    implemented: false,
    description: 'Fault location and diagnosis',
    note: 'Service directory exists but API not implemented',
  },

  fcdsSituation: {
    name: 'FCDS Situation Awareness',
    implemented: false,
    description: 'Grid situation assessment and prediction',
    note: 'Service directory exists but API not implemented',
  },

  fcdsDecision: {
    name: 'FCDS Decision',
    implemented: false,
    description: 'Fault handling decision generation',
    note: 'Service directory exists but API not implemented',
  },
};

/**
 * Check if a service is available
 */
export function isServiceAvailable(serviceKey: keyof typeof SERVICE_STATUS): boolean {
  const service = SERVICE_STATUS[serviceKey];
  if (!service) {
    console.warn(`Unknown service key: ${serviceKey}`);
    return false;
  }
  return service.implemented;
}

/**
 * Get service configuration
 */
export function getServiceConfig(serviceKey: string): ServiceConfig | null {
  return SERVICE_STATUS[serviceKey] || null;
}

/**
 * List all implemented services
 */
export function listImplementedServices(): ServiceConfig[] {
  return Object.values(SERVICE_STATUS).filter(s => s.implemented);
}

/**
 * List all unimplemented services
 */
export function listUnimplementedServices(): ServiceConfig[] {
  return Object.values(SERVICE_STATUS).filter(s => !s.implemented);
}

/**
 * Service availability error
 */
export class ServiceNotAvailableError extends Error {
  constructor(serviceKey: string) {
    const service = SERVICE_STATUS[serviceKey];
    super(
      `Service '${serviceKey}' (${service?.name || 'Unknown'}) is not implemented yet. ` +
      `Please check SERVICE_STATUS configuration.`
    );
    this.name = 'ServiceNotAvailableError';
  }
}
