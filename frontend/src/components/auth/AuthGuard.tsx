/**
 * Auth Guard Component
 *
 * Protects routes by checking authentication and permissions
 * Redirects unauthorized users to login or 403 page
 */

import React, { ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { Shield, Lock } from 'lucide-react';
import { useAuthStore } from '../../stores/authStore';

export interface AuthGuardProps {
  /** Child components to render if authorized */
  children: ReactNode;
  /** Required permissions (any) */
  requiredPermissions?: string[];
  /** Required permissions (all) */
  requiredAllPermissions?: string[];
  /** Required roles */
  requiredRoles?: string[];
  /** Fallback component for unauthorized access */
  fallback?: ReactNode;
}

export function AuthGuard({
  children,
  requiredPermissions,
  requiredAllPermissions,
  requiredRoles,
  fallback,
}: AuthGuardProps): React.ReactElement {
  // ⚠️ TEMPORARY: 临时关闭认证检查，允许直接访问
  // TODO: 恢复生产环境时需要移除这个临时绕过
  return <>{children}</>;

  /* 原认证逻辑已临时禁用
  const location = useLocation();
  const {
    isAuthenticated,
    hasPermission,
    hasAnyPermission,
    hasAllPermissions,
    hasRole,
  } = useAuthStore();

  // Check authentication
  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  // Check role requirements
  if (requiredRoles && requiredRoles.length > 0) {
    const hasRequiredRole = requiredRoles.some((role) => hasRole(role));
    if (!hasRequiredRole) {
      return (fallback as React.ReactElement) || <ForbiddenPage requiredRoles={requiredRoles} />;
    }
  }

  // Check permission requirements (any)
  if (requiredPermissions && requiredPermissions.length > 0) {
    if (!hasAnyPermission(requiredPermissions)) {
      return (fallback as React.ReactElement) || <ForbiddenPage requiredPermissions={requiredPermissions} />;
    }
  }

  // Check permission requirements (all)
  if (requiredAllPermissions && requiredAllPermissions.length > 0) {
    if (!hasAllPermissions(requiredAllPermissions)) {
      return (fallback as React.ReactElement) || <ForbiddenPage requiredPermissions={requiredAllPermissions} />;
    }
  }

  return <>{children}</>;
  */
}

// 403 Forbidden Page
function ForbiddenPage({
  requiredPermissions,
  requiredRoles,
}: {
  requiredPermissions?: string[];
  requiredRoles?: string[];
}) {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-900 px-4">
      <div className="text-center max-w-md">
        <div className="inline-flex items-center justify-center w-20 h-20 bg-red-500/10 border-2 border-red-500/50 rounded-full mb-6">
          <Lock className="w-10 h-10 text-red-500" />
        </div>

        <h1 className="text-4xl font-bold text-white mb-4">
          403 - Forbidden
        </h1>

        <p className="text-gray-400 mb-6">
          You don't have permission to access this page.
        </p>

        {(requiredPermissions || requiredRoles) && (
          <div className="bg-gray-800 border border-gray-700 rounded-lg p-4 mb-6">
            <h2 className="text-sm font-medium text-gray-300 mb-2">
              Required Access:
            </h2>
            <div className="space-y-1 text-sm text-gray-400">
              {requiredRoles && requiredRoles.length > 0 && (
                <p>Roles: {requiredRoles.join(', ')}</p>
              )}
              {requiredPermissions && requiredPermissions.length > 0 && (
                <p>Permissions: {requiredPermissions.join(', ')}</p>
              )}
            </div>
          </div>
        )}

        <p className="text-sm text-gray-500 mb-4">
          If you believe this is an error, please contact your system administrator.
        </p>

        <div className="flex gap-3 justify-center">
          <button
            onClick={() => window.history.back()}
            className="px-4 py-2 bg-gray-800 hover:bg-gray-700 text-white rounded-lg transition-colors"
          >
            Go Back
          </button>
          <a
            href="/"
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
          >
            Go to Home
          </a>
        </div>
      </div>
    </div>
  );
}

/**
 * Public Route Component
 *
 * For routes that should only be accessible when not authenticated
 * (e.g., login, register)
 */
export interface PublicRouteProps {
  children: ReactNode;
  redirectTo?: string;
}

export function PublicRoute({ children, redirectTo = '/' }: PublicRouteProps): React.ReactElement {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);

  if (isAuthenticated) {
    return <Navigate to={redirectTo} replace />;
  }

  return <>{children}</>;
}
