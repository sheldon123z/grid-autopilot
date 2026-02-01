/**
 * Permission Hook
 *
 * Convenient hooks for checking user permissions in components.
 * Provides reactive permission checking with proper TypeScript support.
 */

import { useAuthStore } from '../stores/authStore';

/**
 * Check if the current user has a specific permission
 *
 * @example
 * const canDeleteUsers = usePermission('users:delete');
 * if (canDeleteUsers) {
 *   // show delete button
 * }
 */
export function usePermission(permission: string): boolean {
  return useAuthStore((state) => state.hasPermission(permission));
}

/**
 * Check if the current user has any of the specified permissions
 *
 * @example
 * const canManageUsers = useAnyPermission(['users:create', 'users:update', 'users:delete']);
 */
export function useAnyPermission(permissions: string[]): boolean {
  return useAuthStore((state) => state.hasAnyPermission(permissions));
}

/**
 * Check if the current user has all of the specified permissions
 *
 * @example
 * const canFullyManageUsers = useAllPermissions(['users:read', 'users:write', 'users:delete']);
 */
export function useAllPermissions(permissions: string[]): boolean {
  return useAuthStore((state) => state.hasAllPermissions(permissions));
}

/**
 * Check if the current user has a specific role
 *
 * @example
 * const isAdmin = useRole('admin');
 */
export function useRole(role: string): boolean {
  return useAuthStore((state) => state.hasRole(role));
}

/**
 * Check if the current user has any of the specified roles
 *
 * @example
 * const isPrivileged = useAnyRole(['admin', 'operator']);
 */
export function useAnyRole(roles: string[]): boolean {
  return useAuthStore((state) => {
    return roles.some((role) => state.hasRole(role));
  });
}

/**
 * Get all user permissions
 *
 * @example
 * const { permissions, roles } = useUserPermissions();
 */
export function useUserPermissions(): {
  permissions: string[];
  roles: string[];
  isAuthenticated: boolean;
} {
  return useAuthStore((state) => ({
    permissions: state.user?.permissions || [],
    roles: state.user?.roles || [],
    isAuthenticated: state.isAuthenticated,
  }));
}

/**
 * Combined permission check hook with multiple options
 *
 * @example
 * const { canRead, canWrite, canDelete, isAdmin } = usePermissions({
 *   canRead: 'users:read',
 *   canWrite: 'users:write',
 *   canDelete: 'users:delete',
 *   isAdmin: { role: 'admin' },
 * });
 */
export function usePermissions<T extends Record<string, string | { role: string } | { any: string[] } | { all: string[] }>>(
  checks: T
): Record<keyof T, boolean> {
  const { hasPermission, hasAnyPermission, hasAllPermissions, hasRole } = useAuthStore();

  const result: Record<string, boolean> = {};

  for (const [key, value] of Object.entries(checks)) {
    if (typeof value === 'string') {
      // Single permission check
      result[key] = hasPermission(value);
    } else if ('role' in value) {
      // Role check
      result[key] = hasRole(value.role);
    } else if ('any' in value) {
      // Any permission check
      result[key] = hasAnyPermission(value.any);
    } else if ('all' in value) {
      // All permissions check
      result[key] = hasAllPermissions(value.all);
    }
  }

  return result as Record<keyof T, boolean>;
}

export default usePermission;
