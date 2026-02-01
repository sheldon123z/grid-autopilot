/**
 * User Management API Client
 *
 * Handles all user-related API calls
 */

import apiClient from '../core/http';
import type {
  User,
  UserCreate,
  UserUpdate,
  PaginatedResponse,
  PaginationParams,
} from '../types/auth';

const USER_BASE_URL = '/api/v1/users';

export interface UserFilters extends PaginationParams {
  organization_id?: number;
  is_active?: boolean;
  role?: string;
  [key: string]: string | number | boolean | undefined;
}

export const userApi = {
  /**
   * Get paginated list of users
   */
  async getUsers(filters?: UserFilters): Promise<PaginatedResponse<User>> {
    return apiClient.get<PaginatedResponse<User>>(USER_BASE_URL, {
      params: filters as Record<string, string | number | boolean>,
    });
  },

  /**
   * Get user by ID
   */
  async getUserById(userId: string): Promise<User> {
    return apiClient.get<User>(`${USER_BASE_URL}/${userId}`);
  },

  /**
   * Get current logged-in user
   */
  async getCurrentUser(): Promise<User> {
    return apiClient.get<User>(`${USER_BASE_URL}/me`);
  },

  /**
   * Create new user
   */
  async createUser(user: UserCreate): Promise<User> {
    return apiClient.post<User>(USER_BASE_URL, user);
  },

  /**
   * Update existing user
   */
  async updateUser(userId: string, user: UserUpdate): Promise<User> {
    return apiClient.put<User>(`${USER_BASE_URL}/${userId}`, user);
  },

  /**
   * Update current user's profile
   * @deprecated Use authApi.updateProfile instead
   */
  async updateProfile(user: UserUpdate): Promise<User> {
    return apiClient.put<User>(`${USER_BASE_URL}/me/profile`, user);
  },

  /**
   * Delete user
   */
  async deleteUser(userId: string): Promise<{ message: string }> {
    return apiClient.delete<{ message: string }>(`${USER_BASE_URL}/${userId}`);
  },

  /**
   * Activate user
   */
  async activateUser(userId: string): Promise<{ message: string }> {
    return apiClient.patch<{ message: string }>(
      `${USER_BASE_URL}/${userId}/activate`
    );
  },

  /**
   * Deactivate user
   */
  async deactivateUser(userId: string): Promise<{ message: string }> {
    return apiClient.patch<{ message: string }>(
      `${USER_BASE_URL}/${userId}/deactivate`
    );
  },

  /**
   * Assign roles to user
   */
  async assignRoles(userId: string, roleIds: number[]): Promise<{ message: string }> {
    return apiClient.post<{ message: string }>(
      `${USER_BASE_URL}/${userId}/roles`,
      { role_ids: roleIds }
    );
  },

  /**
   * Toggle user active status
   */
  async toggleUserStatus(userId: string, isActive: boolean): Promise<{ message: string }> {
    return isActive ? this.activateUser(userId) : this.deactivateUser(userId);
  },
};
