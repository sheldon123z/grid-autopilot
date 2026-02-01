/**
 * usePermission Hook Tests
 *
 * Unit tests for permission checking hooks including:
 * - usePermission (single permission)
 * - useAnyPermission (any of multiple permissions)
 * - useAllPermissions (all of multiple permissions)
 * - useRole (single role)
 * - useAnyRole (any of multiple roles)
 * - useUserPermissions (get all permissions)
 * - usePermissions (combined checks)
 */

import { describe, it, expect, beforeEach, vi } from 'vitest';
import { renderHook } from '@testing-library/react';
import {
  usePermission,
  useAnyPermission,
  useAllPermissions,
  useRole,
  useAnyRole,
  useUserPermissions,
  usePermissions,
} from '../usePermission';
import { useAuthStore } from '../../stores/authStore';

// Mock the auth store
vi.mock('../../stores/authStore', () => ({
  useAuthStore: vi.fn(),
}));

describe('usePermission Hooks', () => {
  const mockUser = {
    id: 'user-123',
    username: 'testuser',
    email: 'test@example.com',
    permissions: ['users:read', 'users:write', 'roles:read'],
    roles: ['admin', 'operator'],
  };

  const mockHasPermission = (permission: string) =>
    mockUser.permissions.includes(permission);
  const mockHasAnyPermission = (permissions: string[]) =>
    permissions.some((p) => mockUser.permissions.includes(p));
  const mockHasAllPermissions = (permissions: string[]) =>
    permissions.every((p) => mockUser.permissions.includes(p));
  const mockHasRole = (role: string) => mockUser.roles.includes(role);

  beforeEach(() => {
    vi.clearAllMocks();

    // Default mock implementation
    vi.mocked(useAuthStore).mockImplementation((selector: any) => {
      if (typeof selector === 'function') {
        const state = {
          user: mockUser,
          isAuthenticated: true,
          hasPermission: mockHasPermission,
          hasAnyPermission: mockHasAnyPermission,
          hasAllPermissions: mockHasAllPermissions,
          hasRole: mockHasRole,
        };
        return selector(state);
      }
      return {
        user: mockUser,
        isAuthenticated: true,
        hasPermission: mockHasPermission,
        hasAnyPermission: mockHasAnyPermission,
        hasAllPermissions: mockHasAllPermissions,
        hasRole: mockHasRole,
      };
    });
  });

  describe('usePermission', () => {
    it('should return true when user has the permission', () => {
      const { result } = renderHook(() => usePermission('users:read'));
      expect(result.current).toBe(true);
    });

    it('should return false when user lacks the permission', () => {
      const { result } = renderHook(() => usePermission('users:delete'));
      expect(result.current).toBe(false);
    });

    it('should handle empty permission string', () => {
      const { result } = renderHook(() => usePermission(''));
      expect(result.current).toBe(false);
    });
  });

  describe('useAnyPermission', () => {
    it('should return true when user has any of the permissions', () => {
      const { result } = renderHook(() =>
        useAnyPermission(['users:read', 'users:delete'])
      );
      expect(result.current).toBe(true);
    });

    it('should return false when user has none of the permissions', () => {
      const { result } = renderHook(() =>
        useAnyPermission(['users:delete', 'admin:write'])
      );
      expect(result.current).toBe(false);
    });

    it('should return false for empty array', () => {
      const { result } = renderHook(() => useAnyPermission([]));
      expect(result.current).toBe(false);
    });

    it('should return true when user has all of the permissions', () => {
      const { result } = renderHook(() =>
        useAnyPermission(['users:read', 'users:write'])
      );
      expect(result.current).toBe(true);
    });
  });

  describe('useAllPermissions', () => {
    it('should return true when user has all permissions', () => {
      const { result } = renderHook(() =>
        useAllPermissions(['users:read', 'users:write'])
      );
      expect(result.current).toBe(true);
    });

    it('should return false when user is missing any permission', () => {
      const { result } = renderHook(() =>
        useAllPermissions(['users:read', 'users:delete'])
      );
      expect(result.current).toBe(false);
    });

    it('should return true for empty array', () => {
      const { result } = renderHook(() => useAllPermissions([]));
      expect(result.current).toBe(true);
    });

    it('should return false when user has none of the permissions', () => {
      const { result } = renderHook(() =>
        useAllPermissions(['users:delete', 'admin:write'])
      );
      expect(result.current).toBe(false);
    });
  });

  describe('useRole', () => {
    it('should return true when user has the role', () => {
      const { result } = renderHook(() => useRole('admin'));
      expect(result.current).toBe(true);
    });

    it('should return false when user lacks the role', () => {
      const { result } = renderHook(() => useRole('superadmin'));
      expect(result.current).toBe(false);
    });

    it('should handle empty role string', () => {
      const { result } = renderHook(() => useRole(''));
      expect(result.current).toBe(false);
    });
  });

  describe('useAnyRole', () => {
    it('should return true when user has any of the roles', () => {
      const { result } = renderHook(() => useAnyRole(['admin', 'viewer']));
      expect(result.current).toBe(true);
    });

    it('should return false when user has none of the roles', () => {
      const { result } = renderHook(() => useAnyRole(['superadmin', 'viewer']));
      expect(result.current).toBe(false);
    });

    it('should return false for empty array', () => {
      const { result } = renderHook(() => useAnyRole([]));
      expect(result.current).toBe(false);
    });

    it('should return true when user has multiple matching roles', () => {
      const { result } = renderHook(() => useAnyRole(['admin', 'operator']));
      expect(result.current).toBe(true);
    });
  });

  describe('useUserPermissions', () => {
    it('should return user permissions and roles', () => {
      const { result } = renderHook(() => useUserPermissions());
      expect(result.current.permissions).toEqual([
        'users:read',
        'users:write',
        'roles:read',
      ]);
      expect(result.current.roles).toEqual(['admin', 'operator']);
      expect(result.current.isAuthenticated).toBe(true);
    });

    it('should return empty arrays when user is null', () => {
      vi.mocked(useAuthStore).mockImplementation((selector: any) => {
        if (typeof selector === 'function') {
          const state = {
            user: null,
            isAuthenticated: false,
            hasPermission: () => false,
            hasAnyPermission: () => false,
            hasAllPermissions: () => false,
            hasRole: () => false,
          };
          return selector(state);
        }
        return {
          user: null,
          isAuthenticated: false,
        };
      });

      const { result } = renderHook(() => useUserPermissions());
      expect(result.current.permissions).toEqual([]);
      expect(result.current.roles).toEqual([]);
      expect(result.current.isAuthenticated).toBe(false);
    });
  });

  describe('usePermissions (combined checks)', () => {
    it('should check single permissions', () => {
      const { result } = renderHook(() =>
        usePermissions({
          canRead: 'users:read',
          canDelete: 'users:delete',
        })
      );

      expect(result.current.canRead).toBe(true);
      expect(result.current.canDelete).toBe(false);
    });

    it('should check roles', () => {
      const { result } = renderHook(() =>
        usePermissions({
          isAdmin: { role: 'admin' },
          isSuperAdmin: { role: 'superadmin' },
        })
      );

      expect(result.current.isAdmin).toBe(true);
      expect(result.current.isSuperAdmin).toBe(false);
    });

    it('should check any permissions', () => {
      const { result } = renderHook(() =>
        usePermissions({
          canModify: { any: ['users:write', 'users:delete'] },
          canAdmin: { any: ['admin:read', 'admin:write'] },
        })
      );

      expect(result.current.canModify).toBe(true);
      expect(result.current.canAdmin).toBe(false);
    });

    it('should check all permissions', () => {
      const { result } = renderHook(() =>
        usePermissions({
          canManageUsers: { all: ['users:read', 'users:write'] },
          canFullAdmin: { all: ['users:read', 'admin:write'] },
        })
      );

      expect(result.current.canManageUsers).toBe(true);
      expect(result.current.canFullAdmin).toBe(false);
    });

    it('should handle mixed check types', () => {
      const { result } = renderHook(() =>
        usePermissions({
          canRead: 'users:read',
          isAdmin: { role: 'admin' },
          canModifyAny: { any: ['users:write', 'users:delete'] },
          canModifyAll: { all: ['users:read', 'users:write'] },
        })
      );

      expect(result.current.canRead).toBe(true);
      expect(result.current.isAdmin).toBe(true);
      expect(result.current.canModifyAny).toBe(true);
      expect(result.current.canModifyAll).toBe(true);
    });

    it('should handle empty object', () => {
      const { result } = renderHook(() => usePermissions({}));
      expect(result.current).toEqual({});
    });
  });

  describe('Unauthenticated User', () => {
    beforeEach(() => {
      vi.mocked(useAuthStore).mockImplementation((selector: any) => {
        if (typeof selector === 'function') {
          const state = {
            user: null,
            isAuthenticated: false,
            hasPermission: () => false,
            hasAnyPermission: () => false,
            hasAllPermissions: (perms: string[]) => perms.length === 0,
            hasRole: () => false,
          };
          return selector(state);
        }
        return {
          user: null,
          isAuthenticated: false,
          hasPermission: () => false,
          hasAnyPermission: () => false,
          hasAllPermissions: (perms: string[]) => perms.length === 0,
          hasRole: () => false,
        };
      });
    });

    it('usePermission should return false', () => {
      const { result } = renderHook(() => usePermission('users:read'));
      expect(result.current).toBe(false);
    });

    it('useAnyPermission should return false', () => {
      const { result } = renderHook(() =>
        useAnyPermission(['users:read', 'users:write'])
      );
      expect(result.current).toBe(false);
    });

    it('useAllPermissions should return true for empty array', () => {
      const { result } = renderHook(() => useAllPermissions([]));
      expect(result.current).toBe(true);
    });

    it('useRole should return false', () => {
      const { result } = renderHook(() => useRole('admin'));
      expect(result.current).toBe(false);
    });

    it('useAnyRole should return false', () => {
      const { result } = renderHook(() => useAnyRole(['admin', 'operator']));
      expect(result.current).toBe(false);
    });
  });
});
