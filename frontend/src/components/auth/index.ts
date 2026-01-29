/**
 * Auth Components Index
 *
 * Exports all authentication and authorization related components.
 */

export {
  AuthGuard,
  PublicRoute,
  type AuthGuardProps,
  type PublicRouteProps,
} from './AuthGuard';

export {
  PermissionGate,
  withPermission,
  type PermissionGateProps,
} from './PermissionGate';
