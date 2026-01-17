/**
 * AuditApi Unit Tests
 *
 * Tests for audit log API client methods
 */

import { describe, it, expect, beforeEach, vi } from 'vitest';
import { auditApi } from '../auditApi';
import apiClient from '../../core/http';
import type { AuditLog, AuditLogFilters, PaginatedResponse } from '../../types/auth';

// Mock the HTTP client
vi.mock('../../core/http', () => ({
  default: {
    get: vi.fn(),
  },
}));

describe('AuditApi', () => {
  const mockAuditLog: AuditLog = {
    id: 1,
    user_id: 'user-123',
    user_name: 'Test User',
    organization_id: 1,
    organization_name: 'Test Organization',
    action: 'user.create',
    resource_type: 'user',
    resource_id: 'user-456',
    old_values: null,
    new_values: {
      username: 'newuser',
      email: 'new@example.com',
    },
    ip_address: '192.168.1.1',
    user_agent: 'Mozilla/5.0',
    status: 'success',
    error_message: null,
    created_at: '2024-01-01T00:00:00Z',
  };

  const mockPaginatedResponse: PaginatedResponse<AuditLog> = {
    items: [mockAuditLog],
    total: 1,
    page: 1,
    size: 10,
    total_pages: 1,
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('getAuditLogs', () => {
    it('should fetch paginated list of audit logs', async () => {
      vi.mocked(apiClient.get).mockResolvedValue(mockPaginatedResponse);

      const result = await auditApi.getAuditLogs();

      expect(apiClient.get).toHaveBeenCalledWith('/api/v1/audit/logs', {
        params: undefined,
      });
      expect(result).toEqual(mockPaginatedResponse);
    });

    it('should fetch audit logs with filters', async () => {
      const filters: AuditLogFilters = {
        user_id: 'user-123',
        action: 'user.create',
        status: 'success',
        page: 1,
        size: 20,
      };

      vi.mocked(apiClient.get).mockResolvedValue(mockPaginatedResponse);

      await auditApi.getAuditLogs(filters);

      expect(apiClient.get).toHaveBeenCalledWith('/api/v1/audit/logs', {
        params: filters,
      });
    });

    it('should filter by date range', async () => {
      const filters: AuditLogFilters = {
        start_date: '2024-01-01',
        end_date: '2024-01-31',
      };

      vi.mocked(apiClient.get).mockResolvedValue(mockPaginatedResponse);

      await auditApi.getAuditLogs(filters);

      expect(apiClient.get).toHaveBeenCalledWith('/api/v1/audit/logs', {
        params: filters,
      });
    });

    it('should filter by resource type', async () => {
      const filters: AuditLogFilters = {
        resource_type: 'user',
      };

      vi.mocked(apiClient.get).mockResolvedValue(mockPaginatedResponse);

      await auditApi.getAuditLogs(filters);

      expect(apiClient.get).toHaveBeenCalledWith('/api/v1/audit/logs', {
        params: filters,
      });
    });

    it('should handle API errors', async () => {
      const error = new Error('Failed to fetch audit logs');
      vi.mocked(apiClient.get).mockRejectedValue(error);

      await expect(auditApi.getAuditLogs()).rejects.toThrow('Failed to fetch audit logs');
    });
  });

  describe('exportAuditLogs', () => {
    it('should export audit logs to CSV', async () => {
      const mockBlob = new Blob(['csv content'], { type: 'text/csv' });
      vi.mocked(apiClient.get).mockResolvedValue(mockBlob);

      const result = await auditApi.exportAuditLogs();

      expect(apiClient.get).toHaveBeenCalledWith('/api/v1/audit/logs/export', {
        params: undefined,
        responseType: 'blob',
      });
      expect(result).toEqual(mockBlob);
    });

    it('should export audit logs with filters', async () => {
      const filters: AuditLogFilters = {
        user_id: 'user-123',
        start_date: '2024-01-01',
        end_date: '2024-01-31',
      };
      const mockBlob = new Blob(['csv content'], { type: 'text/csv' });
      vi.mocked(apiClient.get).mockResolvedValue(mockBlob);

      await auditApi.exportAuditLogs(filters);

      expect(apiClient.get).toHaveBeenCalledWith('/api/v1/audit/logs/export', {
        params: filters,
        responseType: 'blob',
      });
    });

    it('should handle export errors', async () => {
      const error = new Error('Export failed');
      vi.mocked(apiClient.get).mockRejectedValue(error);

      await expect(auditApi.exportAuditLogs()).rejects.toThrow('Export failed');
    });
  });
});
