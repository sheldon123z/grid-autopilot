/**
 * RoleApi Unit Tests
 *
 * Tests for role and permission management API client methods
 */

import { describe, it, expect, beforeEach, vi } from 'vitest';
import { roleApi, type RoleFilters } from '../roleApi';
import apiClient from '../../core/http';
import type { Role, RoleCreate, RoleUpdate, Permission, PaginatedResponse } from '../../types/auth';

// Mock the HTTP client
vi.mock('../../core/http', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

describe('RoleApi', () => {
  const mockRole: Role = {
    id: 1,
    name: 'Admin',
    slug: 'admin',
    description: 'Administrator role',
    organization_id: 1,
    is_system: false,
    is_default: false,
    permissions: ['users:read', 'users:write', 'roles:read'],
    user_count: 5,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
  };

  const mockPermission: Permission = {
    id: 1,
    resource: 'users',
    action: 'read',
    description: 'Read user data',
    is_system: true,
  };

  const mockPaginatedResponse: PaginatedResponse<Role> = {
    items: [mockRole],
    total: 1,
    page: 1,
    size: 10,
    total_pages: 1,
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('getRoles', () => {
    it('should fetch paginated list of roles', async () => {
      vi.mocked(apiClient.get).mockResolvedValue(mockPaginatedResponse);

      const result = await roleApi.getRoles();

      expect(apiClient.get).toHaveBeenCalledWith('/api/v1/roles', {
        params: undefined,
      });
      expect(result).toEqual(mockPaginatedResponse);
    });

    it('should fetch roles with filters', async () => {
      const filters: RoleFilters = {
        organization_id: 1,
      };

      vi.mocked(apiClient.get).mockResolvedValue(mockPaginatedResponse);

      await roleApi.getRoles(filters);

      expect(apiClient.get).toHaveBeenCalledWith('/api/v1/roles', {
        params: filters,
      });
    });

    it('should handle API errors', async () => {
      const error = new Error('Failed to fetch roles');
      vi.mocked(apiClient.get).mockRejectedValue(error);

      await expect(roleApi.getRoles()).rejects.toThrow('Failed to fetch roles');
    });
  });

  describe('getRoleById', () => {
    it('should fetch role by ID', async () => {
      vi.mocked(apiClient.get).mockResolvedValue(mockRole);

      const result = await roleApi.getRoleById(1);

      expect(apiClient.get).toHaveBeenCalledWith('/api/v1/roles/1');
      expect(result).toEqual(mockRole);
    });

    it('should throw error for non-existent role', async () => {
      const error = new Error('Role not found');
      vi.mocked(apiClient.get).mockRejectedValue(error);

      await expect(roleApi.getRoleById(999)).rejects.toThrow('Role not found');
    });
  });

  describe('createRole', () => {
    it('should create a new role', async () => {
      const newRole: RoleCreate = {
        name: 'Editor',
        slug: 'editor',
        description: 'Editor role',
        organization_id: 1,
        permissions: ['posts:read', 'posts:write'],
      };

      vi.mocked(apiClient.post).mockResolvedValue(mockRole);

      const result = await roleApi.createRole(newRole);

      expect(apiClient.post).toHaveBeenCalledWith('/api/v1/roles', newRole);
      expect(result).toEqual(mockRole);
    });

    it('should throw error on duplicate role slug', async () => {
      const newRole: RoleCreate = {
        name: 'Admin',
        slug: 'admin',
        organization_id: 1,
      };

      const error = new Error('Role slug already exists');
      vi.mocked(apiClient.post).mockRejectedValue(error);

      await expect(roleApi.createRole(newRole)).rejects.toThrow('Role slug already exists');
    });
  });

  describe('updateRole', () => {
    it('should update existing role', async () => {
      const update: RoleUpdate = {
        name: 'Super Admin',
        description: 'Updated description',
      };

      const updatedRole = { ...mockRole, ...update };
      vi.mocked(apiClient.put).mockResolvedValue(updatedRole);

      const result = await roleApi.updateRole(1, update);

      expect(apiClient.put).toHaveBeenCalledWith('/api/v1/roles/1', update);
      expect(result).toEqual(updatedRole);
    });

    it('should throw error for invalid role ID', async () => {
      const update: RoleUpdate = { name: 'Updated Name' };
      const error = new Error('Role not found');
      vi.mocked(apiClient.put).mockRejectedValue(error);

      await expect(roleApi.updateRole(999, update)).rejects.toThrow('Role not found');
    });
  });

  describe('deleteRole', () => {
    it('should delete role by ID', async () => {
      const response = { message: 'Role deleted successfully' };
      vi.mocked(apiClient.delete).mockResolvedValue(response);

      const result = await roleApi.deleteRole(1);

      expect(apiClient.delete).toHaveBeenCalledWith('/api/v1/roles/1');
      expect(result).toEqual(response);
    });

    it('should throw error when deleting non-existent role', async () => {
      const error = new Error('Role not found');
      vi.mocked(apiClient.delete).mockRejectedValue(error);

      await expect(roleApi.deleteRole(999)).rejects.toThrow('Role not found');
    });

    it('should throw error when deleting system role', async () => {
      const error = new Error('Cannot delete system role');
      vi.mocked(apiClient.delete).mockRejectedValue(error);

      await expect(roleApi.deleteRole(1)).rejects.toThrow('Cannot delete system role');
    });
  });

  describe('assignPermissions', () => {
    it('should assign permissions to role', async () => {
      const permissionIds = [1, 2, 3];
      const response = { message: 'Permissions assigned successfully' };
      vi.mocked(apiClient.post).mockResolvedValue(response);

      const result = await roleApi.assignPermissions(1, permissionIds);

      expect(apiClient.post).toHaveBeenCalledWith(
        '/api/v1/roles/1/permissions',
        { permission_ids: permissionIds }
      );
      expect(result).toEqual(response);
    });

    it('should handle empty permission list', async () => {
      const response = { message: 'Permissions assigned successfully' };
      vi.mocked(apiClient.post).mockResolvedValue(response);

      const result = await roleApi.assignPermissions(1, []);

      expect(apiClient.post).toHaveBeenCalledWith(
        '/api/v1/roles/1/permissions',
        { permission_ids: [] }
      );
      expect(result).toEqual(response);
    });
  });

  describe('getPermissions', () => {
    it('should fetch all available permissions', async () => {
      const permissions = [mockPermission];
      vi.mocked(apiClient.get).mockResolvedValue({ items: permissions });

      const result = await roleApi.getPermissions();

      expect(apiClient.get).toHaveBeenCalledWith('/api/v1/permissions');
      expect(result).toEqual(permissions);
    });

    it('should handle empty permissions list', async () => {
      vi.mocked(apiClient.get).mockResolvedValue({ items: [] });

      const result = await roleApi.getPermissions();

      expect(result).toEqual([]);
    });

    it('should handle API errors', async () => {
      const error = new Error('Failed to fetch permissions');
      vi.mocked(apiClient.get).mockRejectedValue(error);

      await expect(roleApi.getPermissions()).rejects.toThrow('Failed to fetch permissions');
    });
  });
});
