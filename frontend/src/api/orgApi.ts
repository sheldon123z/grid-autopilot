/**
 * Organization Management API Client
 *
 * Handles all organization-related API calls
 */

import apiClient from '../core/http';
import type {
  Organization,
  OrganizationCreate,
  OrganizationUpdate,
  PaginatedResponse,
  PaginationParams,
} from '../types/auth';

const ORG_BASE_URL = '/api/v1/organizations';

export const orgApi = {
  /**
   * Get list of organizations
   */
  async getOrganizations(params?: PaginationParams): Promise<PaginatedResponse<Organization>> {
    return apiClient.get<PaginatedResponse<Organization>>(ORG_BASE_URL, {
      params: params as Record<string, string | number | boolean>,
    });
  },

  /**
   * Get organization by ID
   */
  async getOrganizationById(orgId: number): Promise<Organization> {
    return apiClient.get<Organization>(`${ORG_BASE_URL}/${orgId}`);
  },

  /**
   * Create new organization
   */
  async createOrganization(org: OrganizationCreate): Promise<Organization> {
    return apiClient.post<Organization>(ORG_BASE_URL, org);
  },

  /**
   * Update existing organization
   */
  async updateOrganization(orgId: number, org: OrganizationUpdate): Promise<Organization> {
    return apiClient.put<Organization>(`${ORG_BASE_URL}/${orgId}`, org);
  },

  /**
   * Delete organization
   */
  async deleteOrganization(orgId: number): Promise<{ message: string }> {
    return apiClient.delete<{ message: string }>(`${ORG_BASE_URL}/${orgId}`);
  },

  /**
   * Activate organization
   */
  async activateOrganization(orgId: number): Promise<{ message: string }> {
    return apiClient.patch<{ message: string }>(
      `${ORG_BASE_URL}/${orgId}/activate`
    );
  },

  /**
   * Deactivate organization
   */
  async deactivateOrganization(orgId: number): Promise<{ message: string }> {
    return apiClient.patch<{ message: string }>(
      `${ORG_BASE_URL}/${orgId}/deactivate`
    );
  },
};
