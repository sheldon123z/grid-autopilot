/**
 * Audit Log API Client
 *
 * Handles all audit log-related API calls
 */

import apiClient from '../core/http';
import type {
  AuditLog,
  AuditLogFilters,
  PaginatedResponse,
} from '../types/auth';

const AUDIT_BASE_URL = '/api/v1/audit/logs';

export const auditApi = {
  /**
   * Get paginated list of audit logs with filters
   */
  async getAuditLogs(filters?: AuditLogFilters): Promise<PaginatedResponse<AuditLog>> {
    return apiClient.get<PaginatedResponse<AuditLog>>(AUDIT_BASE_URL, {
      params: filters as Record<string, string | number | boolean>,
    });
  },

  /**
   * Export audit logs to CSV
   */
  async exportAuditLogs(filters?: AuditLogFilters): Promise<Blob> {
    return apiClient.get<Blob>(`${AUDIT_BASE_URL}/export`, {
      params: filters as Record<string, string | number | boolean>,
      responseType: 'blob',
    });
  },
};
