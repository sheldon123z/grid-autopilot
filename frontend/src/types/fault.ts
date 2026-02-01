/**
 * FCDS Fault Types
 *
 * TypeScript types matching the alarm-fusion and diagnosis backend models.
 * These types are used for frontend-backend integration in the FaultPanel component.
 */

// ============================================
// Alarm Types (from alarm-fusion service)
// ============================================

/**
 * Alarm severity levels matching backend AlarmSeverity enum
 */
export type AlarmSeverity = "critical" | "major" | "minor" | "warning" | "info";

/**
 * Alarm type categories matching backend AlarmType enum
 */
export type AlarmType =
  | "protection_trip"
  | "overcurrent"
  | "overvoltage"
  | "undervoltage"
  | "overload"
  | "ground_fault"
  | "communication"
  | "equipment"
  | "environmental"
  | "other";

/**
 * Alarm processing status
 */
export type AlarmProcessingStatus =
  | "received"
  | "processing"
  | "deduplicated"
  | "enriched"
  | "correlated"
  | "aggregated"
  | "forwarded"
  | "failed";

/**
 * Request model for submitting alarms
 */
export interface AlarmRequest {
  device_id: string;
  alarm_type: string;
  severity: string;
  description?: string;
  source?: string;
  measured_value?: number;
  threshold_value?: number;
  timestamp?: string;
  properties?: Record<string, unknown>;
}

/**
 * Response model for alarm submission
 */
export interface AlarmResponse {
  alarm_id: string;
  device_id: string;
  alarm_type: string;
  severity: string;
  processing_status: string;
  is_duplicate: boolean;
  correlation_id?: string;
  group_id?: string;
}

/**
 * Alarm event data from WebSocket
 */
export interface AlarmEvent {
  alarm_id: string;
  device_id: string;
  alarm_type: AlarmType;
  severity: AlarmSeverity;
  description: string;
  source: string;
  measured_value?: number;
  threshold_value?: number;
  timestamp: string;
  processing_status: AlarmProcessingStatus;
  is_duplicate: boolean;
  correlation_id?: string;
  properties: Record<string, unknown>;
}

/**
 * Request model for alarm correlation
 */
export interface CorrelationRequest {
  alarm_ids: string[];
  time_window_seconds?: number;
  include_spatial?: boolean;
  include_temporal?: boolean;
}

/**
 * Response model for correlation results
 */
export interface CorrelationResponse {
  correlations: CorrelationResult[];
  total_alarms_analyzed: number;
  processing_time_ms: number;
}

/**
 * Single correlation result
 */
export interface CorrelationResult {
  correlation_id: string;
  rule_id: string;
  rule_type: "temporal" | "spatial";
  confidence: number;
  alarm_ids: string[];
  root_alarm_id?: string;
  created_at: string;
  properties: Record<string, unknown>;
}

/**
 * Alarm group from aggregation
 */
export interface AlarmGroup {
  group_id: string;
  group_key: string;
  alarms: AlarmEvent[];
  alarm_count: number;
  first_alarm_time: string;
  last_alarm_time: string;
  severity: AlarmSeverity;
  is_active: boolean;
  properties: Record<string, unknown>;
}

/**
 * Aggregated alarms response
 */
export interface AggregatedAlarmsResponse {
  groups: AlarmGroup[];
  total_groups: number;
  storm_status: "normal" | "warning" | "storm";
  storm_info?: StormInfo;
}

/**
 * Storm detection info
 */
export interface StormInfo {
  status: "warning" | "storm" | "ended";
  alarm_count: number;
  start_time: string;
  duration_seconds: number;
  affected_devices: string[];
}

// ============================================
// WebSocket Message Types
// ============================================

/**
 * Base WebSocket message structure
 */
export interface WSMessage<T = unknown> {
  type: string;
  data: T;
  timestamp?: string;
}

/**
 * WebSocket alarm message
 */
export interface WSAlarmMessage extends WSMessage<AlarmEvent> {
  type: "alarm";
}

/**
 * WebSocket pattern match message
 */
export interface WSPatternMatchMessage extends WSMessage<CEPMatch> {
  type: "pattern_match";
}

/**
 * WebSocket storm message
 */
export interface WSStormMessage extends WSMessage<StormInfo> {
  type: "storm";
}

/**
 * WebSocket connection status message
 */
export interface WSConnectedMessage extends WSMessage<{ message: string }> {
  type: "connected";
}

/**
 * WebSocket subscription confirmation
 */
export interface WSSubscribedMessage extends WSMessage<{ topics: string[] }> {
  type: "subscribed";
}

// ============================================
// CEP (Complex Event Processing) Types
// ============================================

/**
 * CEP pattern definition
 */
export interface CEPPattern {
  pattern_id: string;
  name: string;
  description?: string;
  event_type: string;
  conditions: Record<string, unknown>;
  min_occurrences: number;
  window_seconds: number;
  output_event_type: string;
  properties: Record<string, unknown>;
  enabled: boolean;
}

/**
 * CEP pattern match result
 */
export interface CEPMatch {
  match_id: string;
  pattern_id: string;
  pattern_name: string;
  matched_events: string[];
  output_event: Record<string, unknown>;
  match_time: string;
  confidence: number;
}

// ============================================
// Diagnosis Types (from diagnosis service)
// ============================================

/**
 * Fault type classification
 */
export type FaultType =
  | "single_phase_ground"
  | "two_phase_short"
  | "three_phase_short"
  | "two_phase_ground"
  | "broken_line"
  | "overload"
  | "voltage_sag"
  | "voltage_swell"
  | "harmonic"
  | "unknown";

/**
 * Diagnosis status
 */
export type DiagnosisStatus =
  | "pending"
  | "analyzing"
  | "completed"
  | "failed"
  | "needs_review";

/**
 * Electrical features for diagnosis
 */
export interface ElectricalFeatures {
  voltage_a: number;
  voltage_b: number;
  voltage_c: number;
  current_a: number;
  current_b: number;
  current_c: number;
  zero_sequence_voltage?: number;
  zero_sequence_current?: number;
  negative_sequence_voltage?: number;
  negative_sequence_current?: number;
  frequency?: number;
  power_factor?: number;
  active_power?: number;
  reactive_power?: number;
}

/**
 * Alarm info for diagnosis
 */
export interface DiagnosisAlarmInfo {
  alarm_id: string;
  device_id: string;
  alarm_type: string;
  timestamp: string;
  severity: string;
  description?: string;
}

/**
 * Measurement data for fault location
 */
export interface MeasurementData {
  device_id: string;
  measurement_type: string;
  value: number;
  unit: string;
  timestamp: string;
  quality: "good" | "suspect" | "bad";
}

/**
 * Topology info for diagnosis
 */
export interface TopologyInfo {
  device_id: string;
  device_type: string;
  connected_devices: string[];
  voltage_level: string;
  substation?: string;
  feeder?: string;
  distance_from_source?: number;
}

/**
 * Diagnosis request matching backend DiagnoseRequestAPI
 */
export interface DiagnosisRequest {
  event_id: string;
  electrical_features: ElectricalFeatures;
  alarms?: DiagnosisAlarmInfo[];
  measurements?: MeasurementData[];
  topology?: Record<string, TopologyInfo>;
  historical_context?: Record<string, unknown>;
}

/**
 * Fault location result
 */
export interface FaultLocation {
  element_id: string;
  element_type: string;
  location_name: string;
  distance_km?: number;
  confidence: number;
  evidence: string[];
}

/**
 * Diagnosis result matching backend DiagnosisResult
 */
export interface DiagnosisResult {
  request_id: string;
  event_id: string;
  status: DiagnosisStatus;
  primary_fault_type?: FaultType;
  fault_type_probabilities: Record<FaultType, number>;
  fault_locations: FaultLocation[];
  root_cause?: string;
  explanation: string;
  confidence: number;
  recommended_actions: string[];
  processing_time_ms: number;
  timestamp: string;
  diagnostic_chain: DiagnosticStep[];
}

/**
 * Diagnostic reasoning step
 */
export interface DiagnosticStep {
  step: number;
  analysis: string;
  evidence: string[];
  confidence: number;
  timestamp: string;
}

/**
 * Locate request matching backend LocateRequestAPI
 */
export interface LocateRequest {
  event_id: string;
  fault_type: FaultType;
  measurements: MeasurementData[];
  topology?: Record<string, TopologyInfo>;
  alarm_devices?: string[];
}

/**
 * Locate response
 */
export interface LocateResponse {
  event_id: string;
  locations: FaultLocation[];
  primary_location?: FaultLocation;
  timestamp: string;
}

/**
 * Diagnosis history record
 */
export interface DiagnosisHistoryRecord {
  request_id: string;
  event_id: string;
  fault_type?: FaultType;
  location?: string;
  confidence: number;
  timestamp: string;
  outcome?: string;
}

/**
 * Diagnosis history response
 */
export interface DiagnosisHistoryResponse {
  total: number;
  records: DiagnosisHistoryRecord[];
  query_params: {
    fault_type?: string;
    location?: string;
    days?: number;
    limit?: number;
  };
}

/**
 * Diagnosis statistics
 */
export interface DiagnosisStatistics {
  total_diagnoses: number;
  fault_type_distribution: Record<string, number>;
  average_confidence: number;
  timestamp: string;
}

// ============================================
// Combined Fault View Types (for FaultPanel)
// ============================================

/**
 * Risk level for UI display
 */
export type RiskLevel = "low" | "medium" | "high" | "critical";

/**
 * Fault status for UI display
 */
export type FaultStatus = "detected" | "analyzing" | "diagnosed" | "resolved";

/**
 * Combined fault diagnosis for UI display
 * This maps backend data to a UI-friendly format
 */
export interface FaultDiagnosisView {
  id: string;
  faultType: string;
  location: string;
  severity: RiskLevel;
  detectedAt: string;
  affectedArea: string[];
  rootCause: string;
  confidence: number;
  suggestedActions: string[];
  status: FaultStatus;
  diagnosticChain?: DiagnosticStep[];
  // Source data references
  sourceAlarmIds?: string[];
  diagnosisRequestId?: string;
}

/**
 * Map alarm severity to risk level
 */
export function mapAlarmSeverityToRiskLevel(severity: AlarmSeverity): RiskLevel {
  const mapping: Record<AlarmSeverity, RiskLevel> = {
    critical: "critical",
    major: "high",
    minor: "medium",
    warning: "low",
    info: "low",
  };
  return mapping[severity];
}

/**
 * Map diagnosis status to fault status
 */
export function mapDiagnosisStatusToFaultStatus(status: DiagnosisStatus): FaultStatus {
  const mapping: Record<DiagnosisStatus, FaultStatus> = {
    pending: "detected",
    analyzing: "analyzing",
    completed: "diagnosed",
    failed: "analyzing",
    needs_review: "diagnosed",
  };
  return mapping[status];
}

/**
 * Convert diagnosis result to fault diagnosis view
 */
export function diagnosisResultToView(result: DiagnosisResult): FaultDiagnosisView {
  const primaryLocation = result.fault_locations[0];

  return {
    id: result.request_id,
    faultType: result.primary_fault_type?.replace(/_/g, " ") || "Unknown",
    location: primaryLocation?.location_name || "Unknown location",
    severity: mapConfidenceToRiskLevel(result.confidence),
    detectedAt: result.timestamp,
    affectedArea: result.fault_locations.map((loc) => loc.location_name),
    rootCause: result.root_cause || result.explanation,
    confidence: result.confidence,
    suggestedActions: result.recommended_actions,
    status: mapDiagnosisStatusToFaultStatus(result.status),
    diagnosticChain: result.diagnostic_chain,
    diagnosisRequestId: result.request_id,
  };
}

/**
 * Map confidence score to risk level
 */
function mapConfidenceToRiskLevel(confidence: number): RiskLevel {
  if (confidence >= 0.9) return "critical";
  if (confidence >= 0.7) return "high";
  if (confidence >= 0.5) return "medium";
  return "low";
}
