/**
 * UserApi Unit Tests
 *
 * Tests for user management API client methods
 */

import { describe, it, expect, beforeEach, vi } from 'vitest';
import { userApi, type UserFilters } from '../userApi';
import apiClient from '../../core/http';
import type { User, UserCreate, UserUpdate, PaginatedResponse } from '../../types/auth';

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

describe('UserApi', () => {
  const mockUser: User = {
    id: 'user-123',
    username: 'testuser',
    email: 'test@example.com',
    full_name: 'Test User',
    phone: null,
    avatar_url: null,
    organization_id: 1,
    is_active: true,
    is_locked: false,
    failed_login_attempts: 0,
    last_login_at: '2024-01-01T00:00:00Z',
    settings: {},
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
  };

  const mockPaginatedResponse: PaginatedResponse<User> = {
    items: [mockUser],
    total: 1,
    page: 1,
    size: 10,
    total_pages: 1,
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('getUsers', () => {
    it('should fetch paginated list of users', async () => {
      vi.mocked(apiClient.get).mockResolvedValue(mockPaginatedResponse);

      const result = await userApi.getUsers();

      expect(apiClient.get).toHaveBeenCalledWith('/api/v1/users', {
        params: undefined,
      });
      expect(result).toEqual(mockPaginatedResponse);
    });

    it('should fetch users with filters', async () => {
      const filters: UserFilters = {
        organization_id: 1,
        is_active: true,
        page: 1,
        size: 20,
      };

      vi.mocked(apiClient.get).mockResolvedValue(mockPaginatedResponse);

      await userApi.getUsers(filters);

      expect(apiClient.get).toHaveBeenCalledWith('/api/v1/users', {
        params: filters,
      });
    });

    it('should handle API errors', async () => {
      const error = new Error('Failed to fetch users');
      vi.mocked(apiClient.get).mockRejectedValue(error);

      await expect(userApi.getUsers()).rejects.toThrow('Failed to fetch users');
    });
  });

  describe('getUserById', () => {
    it('should fetch user by ID', async () => {
      vi.mocked(apiClient.get).mockResolvedValue(mockUser);

      const result = await userApi.getUserById('user-123');

      expect(apiClient.get).toHaveBeenCalledWith('/api/v1/users/user-123');
      expect(result).toEqual(mockUser);
    });

    it('should throw error for non-existent user', async () => {
      const error = new Error('User not found');
      vi.mocked(apiClient.get).mockRejectedValue(error);

      await expect(userApi.getUserById('invalid-id')).rejects.toThrow('User not found');
    });
  });

  describe('getCurrentUser', () => {
    it('should fetch current logged-in user', async () => {
      vi.mocked(apiClient.get).mockResolvedValue(mockUser);

      const result = await userApi.getCurrentUser();

      expect(apiClient.get).toHaveBeenCalledWith('/api/v1/users/me');
      expect(result).toEqual(mockUser);
    });
  });

  describe('createUser', () => {
    it('should create a new user', async () => {
      const newUser: UserCreate = {
        username: 'newuser',
        email: 'new@example.com',
        full_name: 'New User',
        password: 'password123',
        organization_id: 1,
        role_ids: [1],
      };

      vi.mocked(apiClient.post).mockResolvedValue(mockUser);

      const result = await userApi.createUser(newUser);

      expect(apiClient.post).toHaveBeenCalledWith('/api/v1/users', newUser);
      expect(result).toEqual(mockUser);
    });

    it('should throw error on duplicate username', async () => {
      const newUser: UserCreate = {
        username: 'testuser',
        email: 'test@example.com',
        password: 'password123',
        organization_id: 1,
      };

      const error = new Error('Username already exists');
      vi.mocked(apiClient.post).mockRejectedValue(error);

      await expect(userApi.createUser(newUser)).rejects.toThrow('Username already exists');
    });
  });

  describe('updateUser', () => {
    it('should update existing user', async () => {
      const update: UserUpdate = {
        email: 'updated@example.com',
        full_name: 'Updated Name',
      };

      const updatedUser = { ...mockUser, ...update };
      vi.mocked(apiClient.put).mockResolvedValue(updatedUser);

      const result = await userApi.updateUser('user-123', update);

      expect(apiClient.put).toHaveBeenCalledWith('/api/v1/users/user-123', update);
      expect(result).toEqual(updatedUser);
    });

    it('should throw error for invalid user ID', async () => {
      const update: UserUpdate = { email: 'updated@example.com' };
      const error = new Error('User not found');
      vi.mocked(apiClient.put).mockRejectedValue(error);

      await expect(userApi.updateUser('invalid-id', update)).rejects.toThrow('User not found');
    });
  });

  describe('updateProfile', () => {
    it('should update current user profile', async () => {
      const update: UserUpdate = {
        email: 'updated@example.com',
        full_name: 'Updated Name',
      };

      const updatedUser = { ...mockUser, ...update };
      vi.mocked(apiClient.put).mockResolvedValue(updatedUser);

      const result = await userApi.updateProfile(update);

      expect(apiClient.put).toHaveBeenCalledWith('/api/v1/users/me', update);
      expect(result).toEqual(updatedUser);
    });
  });

  describe('deleteUser', () => {
    it('should delete user by ID', async () => {
      const response = { message: 'User deleted successfully' };
      vi.mocked(apiClient.delete).mockResolvedValue(response);

      const result = await userApi.deleteUser('user-123');

      expect(apiClient.delete).toHaveBeenCalledWith('/api/v1/users/user-123');
      expect(result).toEqual(response);
    });

    it('should throw error when deleting non-existent user', async () => {
      const error = new Error('User not found');
      vi.mocked(apiClient.delete).mockRejectedValue(error);

      await expect(userApi.deleteUser('invalid-id')).rejects.toThrow('User not found');
    });
  });

  describe('activateUser', () => {
    it('should activate user', async () => {
      const response = { message: 'User activated successfully' };
      vi.mocked(apiClient.patch).mockResolvedValue(response);

      const result = await userApi.activateUser('user-123');

      expect(apiClient.patch).toHaveBeenCalledWith('/api/v1/users/user-123/activate');
      expect(result).toEqual(response);
    });
  });

  describe('deactivateUser', () => {
    it('should deactivate user', async () => {
      const response = { message: 'User deactivated successfully' };
      vi.mocked(apiClient.patch).mockResolvedValue(response);

      const result = await userApi.deactivateUser('user-123');

      expect(apiClient.patch).toHaveBeenCalledWith('/api/v1/users/user-123/deactivate');
      expect(result).toEqual(response);
    });
  });

  describe('assignRoles', () => {
    it('should assign roles to user', async () => {
      const roleIds = [1, 2, 3];
      const response = { message: 'Roles assigned successfully' };
      vi.mocked(apiClient.post).mockResolvedValue(response);

      const result = await userApi.assignRoles('user-123', roleIds);

      expect(apiClient.post).toHaveBeenCalledWith(
        '/api/v1/users/user-123/roles',
        { role_ids: roleIds }
      );
      expect(result).toEqual(response);
    });
  });

  describe('toggleUserStatus', () => {
    it('should activate user when isActive is true', async () => {
      const response = { message: 'User activated successfully' };
      vi.mocked(apiClient.patch).mockResolvedValue(response);

      const result = await userApi.toggleUserStatus('user-123', true);

      expect(apiClient.patch).toHaveBeenCalledWith('/api/v1/users/user-123/activate');
      expect(result).toEqual(response);
    });

    it('should deactivate user when isActive is false', async () => {
      const response = { message: 'User deactivated successfully' };
      vi.mocked(apiClient.patch).mockResolvedValue(response);

      const result = await userApi.toggleUserStatus('user-123', false);

      expect(apiClient.patch).toHaveBeenCalledWith('/api/v1/users/user-123/deactivate');
      expect(result).toEqual(response);
    });
  });
});
