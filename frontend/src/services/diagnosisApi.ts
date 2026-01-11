/**
 * Diagnosis API Client
 *
 * API client for the FCDS diagnosis service.
 * Provides methods for fault diagnosis, location, history, and statistics.
 */

import type {
  DiagnosisRequest,
  DiagnosisResult,
  LocateRequest,
  LocateResponse,
  DiagnosisHistoryResponse,
  DiagnosisStatistics,
  FaultType,
} from "../types/fault";

// ============================================
// API Configuration
// ============================================

const DIAGNOSIS_API_BASE = "/api/v1/diagnosis";

// ============================================
// HTTP API Methods
// ============================================

/**
 * Execute fault diagnosis
 *
 * Performs full diagnostic analysis including classification, location, and reasoning.
 */
export async function diagnose(request: DiagnosisRequest): Promise<DiagnosisResult> {
  const res = await fetch(`${DIAGNOSIS_API_BASE}/v1/diagnose`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });

  if (!res.ok) {
    const error = await res.text();
    throw new Error(`Diagnosis failed: ${error}`);
  }

  return res.json();
}

/**
 * Locate fault position
 *
 * Uses measurements and topology to determine fault location.
 */
export async function locate(request: LocateRequest): Promise<LocateResponse> {
  const res = await fetch(`${DIAGNOSIS_API_BASE}/v1/locate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      event_id: request.event_id,
      fault_type: request.fault_type,
      measurements: request.measurements,
      topology: request.topology ?? {},
      alarm_devices: request.alarm_devices ?? [],
    }),
  });

  if (!res.ok) {
    const error = await res.text();
    throw new Error(`Fault location failed: ${error}`);
  }

  return res.json();
}

/**
 * Get diagnosis history
 *
 * Retrieves historical diagnosis records with optional filtering.
 */
export async function getHistory(params?: {
  faultType?: FaultType;
  location?: string;
  days?: number;
  limit?: number;
}): Promise<DiagnosisHistoryResponse> {
  const searchParams = new URLSearchParams();

  if (params?.faultType) {
    searchParams.set("fault_type", params.faultType);
  }
  if (params?.location) {
    searchParams.set("location", params.location);
  }
  if (params?.days !== undefined) {
    searchParams.set("days", String(params.days));
  }
  if (params?.limit !== undefined) {
    searchParams.set("limit", String(params.limit));
  }

  const url = `${DIAGNOSIS_API_BASE}/v1/history${searchParams.toString() ? `?${searchParams}` : ""}`;
  const res = await fetch(url);

  if (!res.ok) {
    const error = await res.text();
    throw new Error(`Failed to get diagnosis history: ${error}`);
  }

  return res.json();
}

/**
 * Get diagnosis statistics
 *
 * Returns aggregate statistics about diagnosis operations.
 */
export async function getStatistics(): Promise<DiagnosisStatistics> {
  const res = await fetch(`${DIAGNOSIS_API_BASE}/v1/statistics`);

  if (!res.ok) {
    const error = await res.text();
    throw new Error(`Failed to get diagnosis statistics: ${error}`);
  }

  return res.json();
}

/**
 * Update diagnosis outcome
 *
 * Records the actual outcome for a historical diagnosis (for model improvement).
 */
export async function updateOutcome(
  eventId: string,
  outcome: string
): Promise<{
  event_id: string;
  outcome: string;
  updated_at: string;
}> {
  const res = await fetch(
    `${DIAGNOSIS_API_BASE}/v1/history/${encodeURIComponent(eventId)}/outcome?outcome=${encodeURIComponent(outcome)}`,
    {
      method: "POST",
    }
  );

  if (!res.ok) {
    const error = await res.text();
    throw new Error(`Failed to update outcome: ${error}`);
  }

  return res.json();
}

/**
 * Check diagnosis service health
 */
export async function checkHealth(): Promise<{
  status: string;
  timestamp: string;
  service: string;
  version: string;
}> {
  const res = await fetch(`${DIAGNOSIS_API_BASE}/health`);

  if (!res.ok) {
    throw new Error("Diagnosis service is not healthy");
  }

  return res.json();
}

// ============================================
// Helper Functions
// ============================================

/**
 * Create a basic diagnosis request from alarm data
 *
 * Helper function to construct a diagnosis request from aggregated alarm data.
 */
export function createDiagnosisRequestFromAlarms(
  eventId: string,
  alarms: Array<{
    device_id: string;
    alarm_type: string;
    timestamp: string;
    severity: string;
    description?: string;
  }>,
  electricalFeatures?: Partial<DiagnosisRequest["electrical_features"]>
): DiagnosisRequest {
  // Default electrical features (would be from real measurements in production)
  const defaultFeatures = {
    voltage_a: 220,
    voltage_b: 220,
    voltage_c: 220,
    current_a: 100,
    current_b: 100,
    current_c: 100,
    zero_sequence_voltage: 0,
    zero_sequence_current: 0,
    ...electricalFeatures,
  };

  return {
    event_id: eventId,
    electrical_features: defaultFeatures as DiagnosisRequest["electrical_features"],
    alarms: alarms.map((alarm) => ({
      alarm_id: `ALM_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
      device_id: alarm.device_id,
      alarm_type: alarm.alarm_type,
      timestamp: alarm.timestamp,
      severity: alarm.severity,
      description: alarm.description,
    })),
    measurements: [],
    topology: {},
    historical_context: {},
  };
}

/**
 * Format fault type for display
 */
export function formatFaultType(faultType: FaultType | string): string {
  const displayNames: Record<string, string> = {
    single_phase_ground: "Single Phase Ground Fault",
    two_phase_short: "Two Phase Short Circuit",
    three_phase_short: "Three Phase Short Circuit",
    two_phase_ground: "Two Phase Ground Fault",
    broken_line: "Broken Line",
    overload: "Overload",
    voltage_sag: "Voltage Sag",
    voltage_swell: "Voltage Swell",
    harmonic: "Harmonic Distortion",
    unknown: "Unknown Fault",
  };

  // Chinese display names
  const displayNamesCN: Record<string, string> = {
    single_phase_ground: "\u5355\u76F8\u63A5\u5730\u6545\u969C",
    two_phase_short: "\u4E24\u76F8\u77ED\u8DEF",
    three_phase_short: "\u4E09\u76F8\u77ED\u8DEF",
    two_phase_ground: "\u4E24\u76F8\u63A5\u5730\u6545\u969C",
    broken_line: "\u65AD\u7EBF\u6545\u969C",
    overload: "\u8FC7\u8D1F\u8377",
    voltage_sag: "\u7535\u538B\u8DCC\u843D",
    voltage_swell: "\u7535\u538B\u9A9A\u5347",
    harmonic: "\u8C10\u6CE2\u7578\u53D8",
    unknown: "\u672A\u77E5\u6545\u969C",
  };

  // Return Chinese name by default
  return displayNamesCN[faultType] || displayNames[faultType] || faultType;
}

/**
 * Get severity color class
 */
export function getSeverityColorClass(confidence: number): string {
  if (confidence >= 0.9) return "text-red-500";
  if (confidence >= 0.7) return "text-orange-500";
  if (confidence >= 0.5) return "text-yellow-500";
  return "text-green-500";
}

// ============================================
// Exported API Object
// ============================================

export const diagnosisApi = {
  // Core operations
  diagnose,
  locate,
  getHistory,
  getStatistics,
  updateOutcome,

  // Health check
  checkHealth,

  // Helpers
  createDiagnosisRequestFromAlarms,
  formatFaultType,
  getSeverityColorClass,
};

export default diagnosisApi;
