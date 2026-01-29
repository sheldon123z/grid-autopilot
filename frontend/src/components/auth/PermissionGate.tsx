/**
 * Permission Gate Component
 *
 * Conditionally renders children based on user permissions.
 * Provides a declarative way to show/hide UI elements based on authorization.
 */

import React, { ReactNode } from 'react';
import { useAuthStore } from '../../stores/authStore';

export interface PermissionGateProps {
  /** Child components to render if authorized */
  children: ReactNode;
  /** Required permissions (user needs ANY of these) */
  permissions?: string[];
  /** Required permissions (user needs ALL of these) */
  allPermissions?: string[];
  /** Required roles (user needs ANY of these) */
  roles?: string[];
  /** Fallback component when not authorized (optional) */
  fallback?: ReactNode;
  /** If true, shows fallback instead of nothing when unauthorized */
  showFallback?: boolean;
}

/**
 * PermissionGate conditionally renders its children based on user permissions.
 *
 * @example
 * // Show delete button only if user has delete permission
 * <PermissionGate permissions={['users:delete']}>
 *   <DeleteButton />
 * </PermissionGate>
 *
 * @example
 * // Show admin section only for admin role
 * <PermissionGate roles={['admin']}>
 *   <AdminSection />
 * </PermissionGate>
 *
 * @example
 * // Show with fallback for unauthorized users
 * <PermissionGate
 *   permissions={['reports:view']}
 *   fallback={<p>You don't have permission to view reports</p>}
 *   showFallback
 * >
 *   <ReportsSection />
 * </PermissionGate>
 *
 * @example
 * // Require all permissions
 * <PermissionGate allPermissions={['users:read', 'users:write']}>
 *   <UserEditor />
 * </PermissionGate>
 */
export function PermissionGate({
  children,
  permissions,
  allPermissions,
  roles,
  fallback = null,
  showFallback = false,
}: PermissionGateProps): React.ReactElement | null {
  const { hasAnyPermission, hasAllPermissions, hasRole } = useAuthStore();

  // Check role requirements
  if (roles && roles.length > 0) {
    const hasRequiredRole = roles.some((role) => hasRole(role));
    if (!hasRequiredRole) {
      return showFallback ? <>{fallback}</> : null;
    }
  }

  // Check permission requirements (any)
  if (permissions && permissions.length > 0) {
    if (!hasAnyPermission(permissions)) {
      return showFallback ? <>{fallback}</> : null;
    }
  }

  // Check permission requirements (all)
  if (allPermissions && allPermissions.length > 0) {
    if (!hasAllPermissions(allPermissions)) {
      return showFallback ? <>{fallback}</> : null;
    }
  }

  return <>{children}</>;
}

/**
 * WithPermission HOC - Wraps a component with permission checking
 *
 * @example
 * const ProtectedButton = withPermission(Button, { permissions: ['users:delete'] });
 */
export function withPermission<P extends object>(
  Component: React.ComponentType<P>,
  gateProps: Omit<PermissionGateProps, 'children'>
) {
  return function PermissionWrappedComponent(props: P) {
    return (
      <PermissionGate {...gateProps}>
        <Component {...props} />
      </PermissionGate>
    );
  };
}

export default PermissionGate;
