/**
 * Register All Card Plugins
 *
 * This file initializes and registers all card plugins with the card registry.
 * Import and call this function early in your application initialization.
 */

import { cardPluginRegistry } from './registry';
import {
  taskCardPlugin,
  planCardPlugin,
  executionLogCardPlugin,
  alarmClusterCardPlugin,
  topologyLocateCardPlugin,
  ticketDraftCardPlugin,
  riskAssessmentCardPlugin,
  cruiseReportCardPlugin,
} from './plugins';

/**
 * Registers all built-in card plugins with the registry.
 * Call this function once during application initialization.
 */
export function registerAllCardPlugins(): void {
  cardPluginRegistry.registerAll([
    taskCardPlugin,
    planCardPlugin,
    executionLogCardPlugin,
    alarmClusterCardPlugin,
    topologyLocateCardPlugin,
    ticketDraftCardPlugin,
    riskAssessmentCardPlugin,
    cruiseReportCardPlugin,
  ]);
}

export default registerAllCardPlugins;
