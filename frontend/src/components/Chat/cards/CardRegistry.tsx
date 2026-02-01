/**
 * CardRegistry Component
 *
 * Registry for dynamic card rendering based on card type.
 * Provides a central place to register and render card components.
 */

import React, { createContext, useContext, useMemo } from 'react';
import type { CardData, CardType } from './index';
import { TaskCard } from './TaskCard';
import { PlanCard } from './PlanCard';
import { ExecutionLogCard } from './ExecutionLogCard';
import { AlarmClusterCard } from './AlarmClusterCard';
import { TopologyLocateCard } from './TopologyLocateCard';
import { TicketDraftCard } from './TicketDraftCard';
import { RiskAssessmentCard } from './RiskAssessmentCard';
import { CruiseReportCard } from './CruiseReportCard';

type CardComponent = React.FC<{
  data: CardData;
  onAction?: (actionId: string, payload?: Record<string, unknown>) => void;
}>;

interface CardRegistryContextType {
  register: (type: CardType, component: CardComponent) => void;
  get: (type: CardType) => CardComponent | undefined;
  render: (data: CardData, onAction?: (actionId: string, payload?: Record<string, unknown>) => void) => React.ReactNode;
}

const CardRegistryContext = createContext<CardRegistryContextType | null>(null);

// Default card registry mapping
const defaultRegistry: Map<CardType, CardComponent> = new Map([
  ['task', TaskCard],
  ['plan', PlanCard],
  ['execution_log', ExecutionLogCard],
  ['alarm_cluster', AlarmClusterCard],
  ['topology_locate', TopologyLocateCard],
  ['ticket_draft', TicketDraftCard],
  ['risk_assessment', RiskAssessmentCard],
  ['cruise_report', CruiseReportCard],
]);

export const CardRegistry: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const registry = useMemo(() => new Map(defaultRegistry), []);

  const contextValue = useMemo<CardRegistryContextType>(() => ({
    register: (type: CardType, component: CardComponent) => {
      registry.set(type, component);
    },
    get: (type: CardType) => registry.get(type),
    render: (data: CardData, onAction) => {
      const Component = registry.get(data.card_type);
      if (!Component) {
        return (
          <div className="p-4 bg-yellow-50 dark:bg-yellow-900/20 rounded-lg border border-yellow-200 dark:border-yellow-800">
            <p className="text-yellow-800 dark:text-yellow-200">
              Unknown card type: {data.card_type}
            </p>
          </div>
        );
      }
      return <Component data={data} onAction={onAction} />;
    },
  }), [registry]);

  return (
    <CardRegistryContext.Provider value={contextValue}>
      {children}
    </CardRegistryContext.Provider>
  );
};

export const useCardRegistry = (): CardRegistryContextType => {
  const context = useContext(CardRegistryContext);
  if (!context) {
    throw new Error('useCardRegistry must be used within a CardRegistry provider');
  }
  return context;
};

/**
 * ChatCardRenderer Component
 *
 * Renders a card based on its data using the card registry.
 */
export const ChatCardRenderer: React.FC<{
  data: CardData;
  onAction?: (actionId: string, payload?: Record<string, unknown>) => void;
}> = ({ data, onAction }) => {
  const registry = useCardRegistry();
  return <>{registry.render(data, onAction)}</>;
};
