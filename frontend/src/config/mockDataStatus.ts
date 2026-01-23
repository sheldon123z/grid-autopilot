/**
 * Update serviceStatus.ts to mark which services have mock data
 */

import { SERVICE_STATUS } from './serviceStatus';

// Mark services with mock data availability
const servicesWithMock = new Set([
  'gmcpDataIngestion',
  'gmcpTimeSeries',
  'gmcpTopology',
  'gmcpKnowledge',
  'gmcpConsistency',
  'gmcpDigitalTwin',
  'isdpScheduling',
  'isdpRetrieval',
  'isdpRisk',
  'isdpTicket',
  'fcdsAlarmFusion',
  'fcdsDiagnosis',
  'fcdsSituation',
  'fcdsDecision',
]);

export function hasMockData(serviceKey: string): boolean {
  return servicesWithMock.has(serviceKey);
}

export function getServicesWithMock(): string[] {
  return Array.from(servicesWithMock);
}

export function getServicesWithoutMock(): string[] {
  return Object.keys(SERVICE_STATUS).filter(key => {
    const service = SERVICE_STATUS[key];
    return !service.implemented && !servicesWithMock.has(key);
  });
}
