/**
 * OrgApi Unit Tests
 *
 * Tests for organization management API client methods
 */

import { describe, it, expect, beforeEach, vi } from 'vitest';
import { orgApi } from '../orgApi';
import apiClient from '../../core/http';
import type {
  Organization,
  OrganizationCreate,
  OrganizationUpdate,
  PaginatedResponse,
  PaginationParams,
} from '../../types/auth';

// Mock the HTTP client
vi.mock('../../core/http', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
    patch: vi.fn(),
  },
}));

describe('OrgApi', () => {
  const mockOrganization: Organization = {
    id: 1,
    name: 'Test Organization',
    slug: 'test-org',
    description: 'Test organization description',
    logo_url: 'https://example.com/logo.png',
    settings: {},
    is_active: true,
    user_count: 10,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
  };

  const mockPaginatedResponse: PaginatedResponse<Organization> = {
    items: [mockOrganization],
    total: 1,
    page: 1,
    size: 10,
    total_pages: 1,
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('getOrganizations', () => {
    it('should fetch paginated list of organizations', async () => {
      vi.mocked(apiClient.get).mockResolvedValue(mockPaginatedResponse);

      const result = await orgApi.getOrganizations();

      expect(apiClient.get).toHaveBeenCalledWith('/api/v1/organizations', {
        params: undefined,
      });
      expect(result).toEqual(mockPaginatedResponse);
    });

    it('should fetch organizations with pagination params', async () => {
      const params: PaginationParams = {
        page: 2,
        size: 20,
        search: 'test',
      };

      vi.mocked(apiClient.get).mockResolvedValue(mockPaginatedResponse);

      await orgApi.getOrganizations(params);

      expect(apiClient.get).toHaveBeenCalledWith('/api/v1/organizations', {
        params,
      });
    });

    it('should handle API errors', async () => {
      const error = new Error('Failed to fetch organizations');
      vi.mocked(apiClient.get).mockRejectedValue(error);

      await expect(orgApi.getOrganizations()).rejects.toThrow('Failed to fetch organizations');
    });
  });

  describe('getOrganizationById', () => {
    it('should fetch organization by ID', async () => {
      vi.mocked(apiClient.get).mockResolvedValue(mockOrganization);

      const result = await orgApi.getOrganizationById(1);

      expect(apiClient.get).toHaveBeenCalledWith('/api/v1/organizations/1');
      expect(result).toEqual(mockOrganization);
    });

    it('should throw error for non-existent organization', async () => {
      const error = new Error('Organization not found');
      vi.mocked(apiClient.get).mockRejectedValue(error);

      await expect(orgApi.getOrganizationById(999)).rejects.toThrow('Organization not found');
    });
  });

  describe('createOrganization', () => {
    it('should create a new organization', async () => {
      const newOrg: OrganizationCreate = {
        name: 'New Organization',
        slug: 'new-org',
        description: 'New organization description',
      };

      vi.mocked(apiClient.post).mockResolvedValue(mockOrganization);

      const result = await orgApi.createOrganization(newOrg);

      expect(apiClient.post).toHaveBeenCalledWith('/api/v1/organizations', newOrg);
      expect(result).toEqual(mockOrganization);
    });

    it('should create organization with minimal data', async () => {
      const newOrg: OrganizationCreate = {
        name: 'New Organization',
        slug: 'new-org',
      };

      vi.mocked(apiClient.post).mockResolvedValue(mockOrganization);

      await orgApi.createOrganization(newOrg);

      expect(apiClient.post).toHaveBeenCalledWith('/api/v1/organizations', newOrg);
    });

    it('should throw error on duplicate organization slug', async () => {
      const newOrg: OrganizationCreate = {
        name: 'Test Organization',
        slug: 'test-org',
      };

      const error = new Error('Organization slug already exists');
      vi.mocked(apiClient.post).mockRejectedValue(error);

      await expect(orgApi.createOrganization(newOrg)).rejects.toThrow('Organization slug already exists');
    });
  });

  describe('updateOrganization', () => {
    it('should update existing organization', async () => {
      const update: OrganizationUpdate = {
        name: 'Updated Organization',
        description: 'Updated description',
      };

      const updatedOrg = { ...mockOrganization, ...update };
      vi.mocked(apiClient.put).mockResolvedValue(updatedOrg);

      const result = await orgApi.updateOrganization(1, update);

      expect(apiClient.put).toHaveBeenCalledWith('/api/v1/organizations/1', update);
      expect(result).toEqual(updatedOrg);
    });

    it('should update organization logo', async () => {
      const update: OrganizationUpdate = {
        logo_url: 'https://example.com/new-logo.png',
      };

      const updatedOrg = { ...mockOrganization, ...update };
      vi.mocked(apiClient.put).mockResolvedValue(updatedOrg);

      const result = await orgApi.updateOrganization(1, update);

      expect(result.logo_url).toBe('https://example.com/new-logo.png');
    });

    it('should throw error for invalid organization ID', async () => {
      const update: OrganizationUpdate = { name: 'Updated Name' };
      const error = new Error('Organization not found');
      vi.mocked(apiClient.put).mockRejectedValue(error);

      await expect(orgApi.updateOrganization(999, update)).rejects.toThrow('Organization not found');
    });
  });

  describe('deleteOrganization', () => {
    it('should delete organization by ID', async () => {
      const response = { message: 'Organization deleted successfully' };
      vi.mocked(apiClient.delete).mockResolvedValue(response);

      const result = await orgApi.deleteOrganization(1);

      expect(apiClient.delete).toHaveBeenCalledWith('/api/v1/organizations/1');
      expect(result).toEqual(response);
    });

    it('should throw error when deleting non-existent organization', async () => {
      const error = new Error('Organization not found');
      vi.mocked(apiClient.delete).mockRejectedValue(error);

      await expect(orgApi.deleteOrganization(999)).rejects.toThrow('Organization not found');
    });

    it('should throw error when deleting organization with active users', async () => {
      const error = new Error('Cannot delete organization with active users');
      vi.mocked(apiClient.delete).mockRejectedValue(error);

      await expect(orgApi.deleteOrganization(1)).rejects.toThrow('Cannot delete organization with active users');
    });
  });

  describe('activateOrganization', () => {
    it('should activate organization', async () => {
      const response = { message: 'Organization activated successfully' };
      vi.mocked(apiClient.patch).mockResolvedValue(response);

      const result = await orgApi.activateOrganization(1);

      expect(apiClient.patch).toHaveBeenCalledWith('/api/v1/organizations/1/activate');
      expect(result).toEqual(response);
    });

    it('should throw error for non-existent organization', async () => {
      const error = new Error('Organization not found');
      vi.mocked(apiClient.patch).mockRejectedValue(error);

      await expect(orgApi.activateOrganization(999)).rejects.toThrow('Organization not found');
    });
  });

  describe('deactivateOrganization', () => {
    it('should deactivate organization', async () => {
      const response = { message: 'Organization deactivated successfully' };
      vi.mocked(apiClient.patch).mockResolvedValue(response);

      const result = await orgApi.deactivateOrganization(1);

      expect(apiClient.patch).toHaveBeenCalledWith('/api/v1/organizations/1/deactivate');
      expect(result).toEqual(response);
    });

    it('should throw error for non-existent organization', async () => {
      const error = new Error('Organization not found');
      vi.mocked(apiClient.patch).mockRejectedValue(error);

      await expect(orgApi.deactivateOrganization(999)).rejects.toThrow('Organization not found');
    });
  });
});
