/**
 * PermissionGate Component Tests
 *
 * Unit tests for the PermissionGate component including:
 * - Permission-based rendering
 * - Role-based rendering
 * - Fallback rendering
 * - withPermission HOC
 */

import React from 'react';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { PermissionGate, withPermission } from '../PermissionGate';
import { useAuthStore } from '../../../stores/authStore';

// Mock the auth store
vi.mock('../../../stores/authStore', () => ({
  useAuthStore: vi.fn(),
}));

describe('PermissionGate', () => {
  const mockUser = {
    id: 'user-123',
    username: 'testuser',
    email: 'test@example.com',
    permissions: ['users:read', 'users:write', 'roles:read'],
    roles: ['admin', 'operator'],
  };

  const mockHasAnyPermission = (permissions: string[]) =>
    permissions.some((p) => mockUser.permissions.includes(p));
  const mockHasAllPermissions = (permissions: string[]) =>
    permissions.every((p) => mockUser.permissions.includes(p));
  const mockHasRole = (role: string) => mockUser.roles.includes(role);

  beforeEach(() => {
    vi.clearAllMocks();

    // Default mock - authenticated user with permissions
    vi.mocked(useAuthStore).mockReturnValue({
      hasAnyPermission: mockHasAnyPermission,
      hasAllPermissions: mockHasAllPermissions,
      hasRole: mockHasRole,
    });
  });

  describe('Permission-based Rendering', () => {
    it('should render children when user has required permission', () => {
      render(
        <PermissionGate permissions={['users:read']}>
          <div data-testid="protected-content">Protected Content</div>
        </PermissionGate>
      );

      expect(screen.getByTestId('protected-content')).toBeInTheDocument();
      expect(screen.getByText('Protected Content')).toBeInTheDocument();
    });

    it('should not render children when user lacks required permission', () => {
      render(
        <PermissionGate permissions={['users:delete']}>
          <div data-testid="protected-content">Protected Content</div>
        </PermissionGate>
      );

      expect(screen.queryByTestId('protected-content')).not.toBeInTheDocument();
    });

    it('should render when user has any of the permissions', () => {
      render(
        <PermissionGate permissions={['users:read', 'users:delete']}>
          <div data-testid="protected-content">Protected Content</div>
        </PermissionGate>
      );

      expect(screen.getByTestId('protected-content')).toBeInTheDocument();
    });

    it('should not render when user has none of the permissions', () => {
      render(
        <PermissionGate permissions={['users:delete', 'admin:write']}>
          <div data-testid="protected-content">Protected Content</div>
        </PermissionGate>
      );

      expect(screen.queryByTestId('protected-content')).not.toBeInTheDocument();
    });
  });

  describe('All Permissions Requirement', () => {
    it('should render when user has all required permissions', () => {
      render(
        <PermissionGate allPermissions={['users:read', 'users:write']}>
          <div data-testid="protected-content">Protected Content</div>
        </PermissionGate>
      );

      expect(screen.getByTestId('protected-content')).toBeInTheDocument();
    });

    it('should not render when user is missing any required permission', () => {
      render(
        <PermissionGate allPermissions={['users:read', 'users:delete']}>
          <div data-testid="protected-content">Protected Content</div>
        </PermissionGate>
      );

      expect(screen.queryByTestId('protected-content')).not.toBeInTheDocument();
    });

    it('should render when allPermissions is empty', () => {
      render(
        <PermissionGate allPermissions={[]}>
          <div data-testid="protected-content">Protected Content</div>
        </PermissionGate>
      );

      expect(screen.getByTestId('protected-content')).toBeInTheDocument();
    });
  });

  describe('Role-based Rendering', () => {
    it('should render children when user has required role', () => {
      render(
        <PermissionGate roles={['admin']}>
          <div data-testid="admin-content">Admin Content</div>
        </PermissionGate>
      );

      expect(screen.getByTestId('admin-content')).toBeInTheDocument();
    });

    it('should not render children when user lacks required role', () => {
      render(
        <PermissionGate roles={['superadmin']}>
          <div data-testid="admin-content">Admin Content</div>
        </PermissionGate>
      );

      expect(screen.queryByTestId('admin-content')).not.toBeInTheDocument();
    });

    it('should render when user has any of the roles', () => {
      render(
        <PermissionGate roles={['admin', 'viewer']}>
          <div data-testid="admin-content">Admin Content</div>
        </PermissionGate>
      );

      expect(screen.getByTestId('admin-content')).toBeInTheDocument();
    });
  });

  describe('Fallback Rendering', () => {
    it('should not show fallback by default when unauthorized', () => {
      render(
        <PermissionGate
          permissions={['users:delete']}
          fallback={<div data-testid="fallback">No Access</div>}
        >
          <div data-testid="protected-content">Protected Content</div>
        </PermissionGate>
      );

      expect(screen.queryByTestId('protected-content')).not.toBeInTheDocument();
      expect(screen.queryByTestId('fallback')).not.toBeInTheDocument();
    });

    it('should show fallback when showFallback is true and unauthorized', () => {
      render(
        <PermissionGate
          permissions={['users:delete']}
          fallback={<div data-testid="fallback">No Access</div>}
          showFallback
        >
          <div data-testid="protected-content">Protected Content</div>
        </PermissionGate>
      );

      expect(screen.queryByTestId('protected-content')).not.toBeInTheDocument();
      expect(screen.getByTestId('fallback')).toBeInTheDocument();
      expect(screen.getByText('No Access')).toBeInTheDocument();
    });

    it('should not show fallback when authorized', () => {
      render(
        <PermissionGate
          permissions={['users:read']}
          fallback={<div data-testid="fallback">No Access</div>}
          showFallback
        >
          <div data-testid="protected-content">Protected Content</div>
        </PermissionGate>
      );

      expect(screen.getByTestId('protected-content')).toBeInTheDocument();
      expect(screen.queryByTestId('fallback')).not.toBeInTheDocument();
    });

    it('should handle text fallback', () => {
      render(
        <PermissionGate
          permissions={['users:delete']}
          fallback="Access denied"
          showFallback
        >
          <div>Protected Content</div>
        </PermissionGate>
      );

      expect(screen.getByText('Access denied')).toBeInTheDocument();
    });
  });

  describe('Combined Requirements', () => {
    it('should render when both roles and permissions are satisfied', () => {
      render(
        <PermissionGate roles={['admin']} permissions={['users:read']}>
          <div data-testid="protected-content">Protected Content</div>
        </PermissionGate>
      );

      expect(screen.getByTestId('protected-content')).toBeInTheDocument();
    });

    it('should not render when role is missing but permission is present', () => {
      render(
        <PermissionGate roles={['superadmin']} permissions={['users:read']}>
          <div data-testid="protected-content">Protected Content</div>
        </PermissionGate>
      );

      expect(screen.queryByTestId('protected-content')).not.toBeInTheDocument();
    });

    it('should not render when permission is missing but role is present', () => {
      render(
        <PermissionGate roles={['admin']} permissions={['users:delete']}>
          <div data-testid="protected-content">Protected Content</div>
        </PermissionGate>
      );

      expect(screen.queryByTestId('protected-content')).not.toBeInTheDocument();
    });

    it('should render with allPermissions and roles combined', () => {
      render(
        <PermissionGate
          roles={['admin']}
          allPermissions={['users:read', 'users:write']}
        >
          <div data-testid="protected-content">Protected Content</div>
        </PermissionGate>
      );

      expect(screen.getByTestId('protected-content')).toBeInTheDocument();
    });
  });

  describe('No Requirements', () => {
    it('should render children when no permissions or roles specified', () => {
      render(
        <PermissionGate>
          <div data-testid="protected-content">Protected Content</div>
        </PermissionGate>
      );

      expect(screen.getByTestId('protected-content')).toBeInTheDocument();
    });

    it('should render with empty arrays', () => {
      render(
        <PermissionGate permissions={[]} roles={[]} allPermissions={[]}>
          <div data-testid="protected-content">Protected Content</div>
        </PermissionGate>
      );

      expect(screen.getByTestId('protected-content')).toBeInTheDocument();
    });
  });

  describe('withPermission HOC', () => {
    const TestComponent = ({ label }: { label: string }) => (
      <button data-testid="test-button">{label}</button>
    );

    it('should render wrapped component when authorized', () => {
      const ProtectedComponent = withPermission(TestComponent, {
        permissions: ['users:read'],
      });

      render(<ProtectedComponent label="Click Me" />);

      expect(screen.getByTestId('test-button')).toBeInTheDocument();
      expect(screen.getByText('Click Me')).toBeInTheDocument();
    });

    it('should not render wrapped component when unauthorized', () => {
      const ProtectedComponent = withPermission(TestComponent, {
        permissions: ['users:delete'],
      });

      render(<ProtectedComponent label="Click Me" />);

      expect(screen.queryByTestId('test-button')).not.toBeInTheDocument();
    });

    it('should render fallback for HOC when unauthorized with showFallback', () => {
      const ProtectedComponent = withPermission(TestComponent, {
        permissions: ['users:delete'],
        fallback: <span data-testid="hoc-fallback">No Access</span>,
        showFallback: true,
      });

      render(<ProtectedComponent label="Click Me" />);

      expect(screen.queryByTestId('test-button')).not.toBeInTheDocument();
      expect(screen.getByTestId('hoc-fallback')).toBeInTheDocument();
    });

    it('should work with role requirements in HOC', () => {
      const ProtectedComponent = withPermission(TestComponent, {
        roles: ['admin'],
      });

      render(<ProtectedComponent label="Admin Button" />);

      expect(screen.getByTestId('test-button')).toBeInTheDocument();
      expect(screen.getByText('Admin Button')).toBeInTheDocument();
    });
  });

  describe('Unauthenticated User', () => {
    beforeEach(() => {
      vi.mocked(useAuthStore).mockReturnValue({
        hasAnyPermission: () => false,
        hasAllPermissions: (perms: string[]) => perms.length === 0,
        hasRole: () => false,
      });
    });

    it('should not render protected content for unauthenticated user', () => {
      render(
        <PermissionGate permissions={['users:read']}>
          <div data-testid="protected-content">Protected Content</div>
        </PermissionGate>
      );

      expect(screen.queryByTestId('protected-content')).not.toBeInTheDocument();
    });

    it('should show fallback for unauthenticated user when showFallback is true', () => {
      render(
        <PermissionGate
          permissions={['users:read']}
          fallback={<div data-testid="fallback">Please log in</div>}
          showFallback
        >
          <div data-testid="protected-content">Protected Content</div>
        </PermissionGate>
      );

      expect(screen.queryByTestId('protected-content')).not.toBeInTheDocument();
      expect(screen.getByTestId('fallback')).toBeInTheDocument();
    });

    it('should render content with no requirements even when unauthenticated', () => {
      render(
        <PermissionGate>
          <div data-testid="public-content">Public Content</div>
        </PermissionGate>
      );

      expect(screen.getByTestId('public-content')).toBeInTheDocument();
    });
  });

  describe('Complex Children', () => {
    it('should render multiple children', () => {
      render(
        <PermissionGate permissions={['users:read']}>
          <div data-testid="child-1">Child 1</div>
          <div data-testid="child-2">Child 2</div>
          <div data-testid="child-3">Child 3</div>
        </PermissionGate>
      );

      expect(screen.getByTestId('child-1')).toBeInTheDocument();
      expect(screen.getByTestId('child-2')).toBeInTheDocument();
      expect(screen.getByTestId('child-3')).toBeInTheDocument();
    });

    it('should render nested PermissionGates', () => {
      render(
        <PermissionGate permissions={['users:read']}>
          <div data-testid="outer-content">Outer Content</div>
          <PermissionGate permissions={['users:write']}>
            <div data-testid="inner-content">Inner Content</div>
          </PermissionGate>
        </PermissionGate>
      );

      expect(screen.getByTestId('outer-content')).toBeInTheDocument();
      expect(screen.getByTestId('inner-content')).toBeInTheDocument();
    });

    it('should handle nested PermissionGates with different permissions', () => {
      render(
        <PermissionGate permissions={['users:read']}>
          <div data-testid="outer-content">Outer Content</div>
          <PermissionGate permissions={['users:delete']}>
            <div data-testid="inner-content">Inner Content</div>
          </PermissionGate>
        </PermissionGate>
      );

      expect(screen.getByTestId('outer-content')).toBeInTheDocument();
      expect(screen.queryByTestId('inner-content')).not.toBeInTheDocument();
    });
  });
});
