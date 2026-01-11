/**
 * Autopilot Chat Card Components
 *
 * This module exports all card components used for rendering
 * structured autopilot responses in the chat interface.
 */

export { CardBase, type CardBaseProps } from './CardBase';
export { CardRegistry, useCardRegistry } from './CardRegistry';
export { TaskCard, type TaskCardProps } from './TaskCard';
export { PlanCard, type PlanCardProps } from './PlanCard';
export { ExecutionLogCard, type ExecutionLogCardProps } from './ExecutionLogCard';
export { AlarmClusterCard, type AlarmClusterCardProps } from './AlarmClusterCard';
export { TopologyLocateCard, type TopologyLocateCardProps } from './TopologyLocateCard';
export { TicketDraftCard, type TicketDraftCardProps } from './TicketDraftCard';
export { RiskAssessmentCard, type RiskAssessmentCardProps } from './RiskAssessmentCard';
export { CruiseReportCard, type CruiseReportCardProps } from './CruiseReportCard';

// Card action handler
export {
  CardActionHandler,
  getCardActionHandler,
  createCardActionHandler,
  useCardActionHandler,
  type ActionResult,
  type ActionType,
  type ToastConfig,
  type ConfirmationConfig,
} from './CardActionHandler';

// Card types for type checking
export type CardType =
  | 'task'
  | 'plan'
  | 'execution_log'
  | 'alarm_cluster'
  | 'topology_locate'
  | 'ticket_draft'
  | 'risk_assessment'
  | 'cruise_report'
  | 'confirmation';

// Card data interface matching backend CardData model
export interface CardAction {
  action_id: string;
  label: string;
  action_type: string;
  payload?: Record<string, unknown>;
  primary?: boolean;
}

export interface CardData {
  card_id: string;
  card_type: CardType;
  title: string;
  content: Record<string, unknown>;
  actions: CardAction[];
  expandable: boolean;
  expanded: boolean;
  metadata?: Record<string, unknown>;
}
