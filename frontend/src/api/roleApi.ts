/**
 * Role Management API Client
 *
 * Handles all role and permission-related API calls
 */

import apiClient from '../core/http';
import type {
  Role,
  RoleCreate,
  RoleUpdate,
  Permission,
  PaginatedResponse,
} from '../types/auth';

const ROLE_BASE_URL = '/api/v1/roles';
const PERMISSION_BASE_URL = '/api/v1/permissions';

export interface RoleFilters {
  organization_id?: number;
  [key: string]: string | number | boolean | undefined;
}

export const roleApi = {
  /**
   * Get list of roles
   */
  async getRoles(filters?: RoleFilters): Promise<PaginatedResponse<Role>> {
    return apiClient.get<PaginatedResponse<Role>>(ROLE_BASE_URL, {
      params: filters as Record<string, string | number | boolean>,
    });
  },

  /**
   * Get role by ID
   */
  async getRoleById(roleId: number): Promise<Role> {
    return apiClient.get<Role>(`${ROLE_BASE_URL}/${roleId}`);
  },

  /**
   * Create new role
   */
  async createRole(role: RoleCreate): Promise<Role> {
    return apiClient.post<Role>(ROLE_BASE_URL, role);
  },

  /**
   * Update existing role
   */
  async updateRole(roleId: number, role: RoleUpdate): Promise<Role> {
    return apiClient.put<Role>(`${ROLE_BASE_URL}/${roleId}`, role);
  },

  /**
   * Delete role
   */
  async deleteRole(roleId: number): Promise<{ message: string }> {
    return apiClient.delete<{ message: string }>(`${ROLE_BASE_URL}/${roleId}`);
  },

  /**
   * Assign permissions to role
   */
  async assignPermissions(roleId: number, permissionIds: number[]): Promise<{ message: string }> {
    return apiClient.post<{ message: string }>(
      `${ROLE_BASE_URL}/${roleId}/permissions`,
      { permission_ids: permissionIds }
    );
  },

  /**
   * Get all available permissions
   */
  async getPermissions(): Promise<Permission[]> {
    const data = await apiClient.get<{ items: Permission[] }>(PERMISSION_BASE_URL);
    return data.items;
  },
};
