// ============================================
// Grid AutoPilot - Store Exports
// ============================================

export { useAppStore, navigationItems, useKeyboardShortcuts } from "./appStore";
export { useAuthStore } from "./authStore";
export {
  useServiceStore,
  serviceConfigs,
  selectOnlineServiceCount,
  selectTotalServiceCount,
  selectPlatformHealth,
  selectCriticalServices,
  type ServiceConfig,
} from "./serviceStore";
export {
  useAlarmStore,
  selectFilteredAlarms,
  selectAlarmCountBySeverity,
  selectUnacknowledgedCount,
  selectCriticalAlarms,
} from "./alarmStore";
export { useChatStore } from "./chatStore";
export { useExecutionStore } from "./executionStore";
export {
  useAgentStore,
  useAgent,
  useAgentPolling,
  useAgentInteraction,
  selectAgentsByType,
  selectRunningAgents,
  selectCompletedAgents,
  selectErrorAgents,
  selectSelectedAgent,
  selectAgentLogs,
  selectAgentToolCalls,
  selectAgentCountByStatus,
  selectActiveAgentCount,
  // Interaction selectors
  selectPhase,
  selectIsProcessing,
  selectIsWaitingHuman,
  selectIntervention,
  selectMessages,
  selectMessagesByRole,
  selectLastAssistantMessage,
  selectAgentExecutions,
  selectRunningSubAgents,
  selectTodoProgress,
  selectTodoPercentage,
  // Types
  type AgentMessage,
  type InterventionRequest,
  type SupervisorPhase,
  type AgentExecInfo,
} from "./agentStore";
export {
  useDecisionStore,
  selectSituationLevel,
  selectOverallScore,
  selectConfidence,
  selectPrediction,
  selectFeedbackCount,
  selectRecentFeedback,
} from "./decisionStore";
export {
  useFaultStore,
  selectActiveFaults,
  selectResolvedFaults,
  selectFaultsBySeverity,
  selectCriticalFaults,
  selectIsDiagnosisInProgress,
} from "./faultStore";
export {
  useDigitalTwinStore,
  selectEquipmentList,
  selectEquipmentById,
  selectEquipmentByType,
  selectSelectedEquipment,
  selectFaultedEquipment,
  selectWarningEquipment,
  selectEquipmentCount,
  selectTopologyByEquipment,
  selectPowerFlowByEquipment,
  selectOverloadedBranches,
} from "./digitalTwinStore";
export {
  useScenarioStore,
  selectSelectedScenario,
  selectPlaybackProgress,
  selectUpcomingEvents,
  selectPastEvents,
  selectScenariosByCategory,
  selectCurrentEvent,
  selectTimeFormatted,
} from "./scenarioStore";
export {
  useLLMConfigStore,
  useActiveProviderInfo,
  useActiveModelInfo,
  useEnabledProviders,
  useConfiguredProviders,
  useProviderConfig,
  useHasConfiguredProvider,
  maskApiKey,
  providerRequiresApiKey,
  isProviderConfigured,
  getProviderDisplayName,
  getModelDisplayName,
  formatContextLength,
} from "./llmConfigStore";
