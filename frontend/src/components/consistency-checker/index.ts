/**
 * ConsistencyChecker Components Index
 *
 * Reusable components for the Consistency Checker page.
 */

// Types and configurations
export type {
  DiscrepancyType,
  SeverityLevel,
  DiscrepancyStatus,
  Discrepancy,
  CheckResult,
  CheckPhase,
  TopologyNode,
  TopologyEdge,
} from "./types";

export {
  GMCP_PRIMARY,
  GMCP_GLOW,
  containerVariants,
  itemVariants,
  cardVariants,
  pulseVariants,
  checkmarkVariants,
  severityConfig,
  statusConfig,
  metricColorConfig,
} from "./types";

// Badge components
export { SeverityBadge, TypeBadge, StatusBadge } from "./Badges";

// Progress components
export { AnimatedCheckmark, PhaseIndicator, AnimatedProgressBar } from "./ProgressComponents";

// Card components
export { MetricCard } from "./MetricCard";
export { DiscrepancyCard } from "./DiscrepancyCard";

// Visualization components
export { TopologyOverlay } from "./TopologyOverlay";
