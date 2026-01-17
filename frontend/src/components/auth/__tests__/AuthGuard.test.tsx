/**
 * AuthGuard Component Tests
 *
 * Tests for authentication guard and permission checking
 */

import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { BrowserRouter, MemoryRouter } from 'react-router-dom';
import { AuthGuard, PublicRoute } from '../AuthGuard';
import { useAuthStore } from '../../../stores/authStore';

// Mock the auth store
vi.mock('../../../stores/authStore', () => ({
  useAuthStore: vi.fn(),
}));

// Mock Navigate component
const mockNavigate = vi.fn();
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom');
  return {
    ...actual,
    Navigate: (props: any) => {
      mockNavigate(props);
      return null;
    },
  };
});

describe('AuthGuard', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockNavigate.mockClear();
  });

  describe('Authentication Check', () => {
    it('should render children when user is authenticated', () => {
      vi.mocked(useAuthStore).mockReturnValue({
        isAuthenticated: true,
        hasPermission: vi.fn(),
        hasAnyPermission: vi.fn(),
        hasAllPermissions: vi.fn(),
        hasRole: vi.fn(),
      } as any);

      render(
        <BrowserRouter>
          <AuthGuard>
            <div>Protected Content</div>
          </AuthGuard>
        </BrowserRouter>
      );

      expect(screen.getByText('Protected Content')).toBeInTheDocument();
    });

    it('should redirect to login when user is not authenticated', () => {
      vi.mocked(useAuthStore).mockReturnValue({
        isAuthenticated: false,
        hasPermission: vi.fn(),
        hasAnyPermission: vi.fn(),
        hasAllPermissions: vi.fn(),
        hasRole: vi.fn(),
      } as any);

      render(
        <MemoryRouter initialEntries={['/protected']}>
          <AuthGuard>
            <div>Protected Content</div>
          </AuthGuard>
        </MemoryRouter>
      );

      expect(mockNavigate).toHaveBeenCalledWith(
        expect.objectContaining({
          to: '/login',
          replace: true,
        })
      );
    });
  });

  describe('Permission Checks', () => {
    it('should render children when user has required permission (any)', () => {
      const mockHasAnyPermission = vi.fn().mockReturnValue(true);

      vi.mocked(useAuthStore).mockReturnValue({
        isAuthenticated: true,
        hasPermission: vi.fn(),
        hasAnyPermission: mockHasAnyPermission,
        hasAllPermissions: vi.fn(),
        hasRole: vi.fn(),
      } as any);

      render(
        <BrowserRouter>
          <AuthGuard requiredPermissions={['users:read', 'users:write']}>
            <div>Protected Content</div>
          </AuthGuard>
        </BrowserRouter>
      );

      expect(screen.getByText('Protected Content')).toBeInTheDocument();
      expect(mockHasAnyPermission).toHaveBeenCalledWith(['users:read', 'users:write']);
    });

    it('should show forbidden page when user lacks required permission (any)', () => {
      const mockHasAnyPermission = vi.fn().mockReturnValue(false);

      vi.mocked(useAuthStore).mockReturnValue({
        isAuthenticated: true,
        hasPermission: vi.fn(),
        hasAnyPermission: mockHasAnyPermission,
        hasAllPermissions: vi.fn(),
        hasRole: vi.fn(),
      } as any);

      render(
        <BrowserRouter>
          <AuthGuard requiredPermissions={['users:read', 'users:write']}>
            <div>Protected Content</div>
          </AuthGuard>
        </BrowserRouter>
      );

      expect(screen.queryByText('Protected Content')).not.toBeInTheDocument();
      expect(screen.getByText('403 - Forbidden')).toBeInTheDocument();
      expect(screen.getByText(/you don't have permission/i)).toBeInTheDocument();
    });

    it('should render children when user has all required permissions', () => {
      const mockHasAllPermissions = vi.fn().mockReturnValue(true);

      vi.mocked(useAuthStore).mockReturnValue({
        isAuthenticated: true,
        hasPermission: vi.fn(),
        hasAnyPermission: vi.fn(),
        hasAllPermissions: mockHasAllPermissions,
        hasRole: vi.fn(),
      } as any);

      render(
        <BrowserRouter>
          <AuthGuard requiredAllPermissions={['users:read', 'users:write']}>
            <div>Protected Content</div>
          </AuthGuard>
        </BrowserRouter>
      );

      expect(screen.getByText('Protected Content')).toBeInTheDocument();
      expect(mockHasAllPermissions).toHaveBeenCalledWith(['users:read', 'users:write']);
    });

    it('should show forbidden page when user lacks all required permissions', () => {
      const mockHasAllPermissions = vi.fn().mockReturnValue(false);

      vi.mocked(useAuthStore).mockReturnValue({
        isAuthenticated: true,
        hasPermission: vi.fn(),
        hasAnyPermission: vi.fn(),
        hasAllPermissions: mockHasAllPermissions,
        hasRole: vi.fn(),
      } as any);

      render(
        <BrowserRouter>
          <AuthGuard requiredAllPermissions={['users:read', 'users:write']}>
            <div>Protected Content</div>
          </AuthGuard>
        </BrowserRouter>
      );

      expect(screen.queryByText('Protected Content')).not.toBeInTheDocument();
      expect(screen.getByText('403 - Forbidden')).toBeInTheDocument();
    });
  });

  describe('Role Checks', () => {
    it('should render children when user has required role', () => {
      const mockHasRole = vi.fn().mockReturnValue(true);

      vi.mocked(useAuthStore).mockReturnValue({
        isAuthenticated: true,
        hasPermission: vi.fn(),
        hasAnyPermission: vi.fn(),
        hasAllPermissions: vi.fn(),
        hasRole: mockHasRole,
      } as any);

      render(
        <BrowserRouter>
          <AuthGuard requiredRoles={['admin']}>
            <div>Admin Content</div>
          </AuthGuard>
        </BrowserRouter>
      );

      expect(screen.getByText('Admin Content')).toBeInTheDocument();
      expect(mockHasRole).toHaveBeenCalledWith('admin');
    });

    it('should show forbidden page when user lacks required role', () => {
      const mockHasRole = vi.fn().mockReturnValue(false);

      vi.mocked(useAuthStore).mockReturnValue({
        isAuthenticated: true,
        hasPermission: vi.fn(),
        hasAnyPermission: vi.fn(),
        hasAllPermissions: vi.fn(),
        hasRole: mockHasRole,
      } as any);

      render(
        <BrowserRouter>
          <AuthGuard requiredRoles={['admin']}>
            <div>Admin Content</div>
          </AuthGuard>
        </BrowserRouter>
      );

      expect(screen.queryByText('Admin Content')).not.toBeInTheDocument();
      expect(screen.getByText('403 - Forbidden')).toBeInTheDocument();
    });

    it('should render children when user has any of the required roles', () => {
      const mockHasRole = vi.fn()
        .mockReturnValueOnce(false) // First role check fails
        .mockReturnValueOnce(true);  // Second role check succeeds

      vi.mocked(useAuthStore).mockReturnValue({
        isAuthenticated: true,
        hasPermission: vi.fn(),
        hasAnyPermission: vi.fn(),
        hasAllPermissions: vi.fn(),
        hasRole: mockHasRole,
      } as any);

      render(
        <BrowserRouter>
          <AuthGuard requiredRoles={['admin', 'editor']}>
            <div>Content</div>
          </AuthGuard>
        </BrowserRouter>
      );

      expect(screen.getByText('Content')).toBeInTheDocument();
    });
  });

  describe('Forbidden Page', () => {
    it('should display required permissions on forbidden page', () => {
      const mockHasAnyPermission = vi.fn().mockReturnValue(false);

      vi.mocked(useAuthStore).mockReturnValue({
        isAuthenticated: true,
        hasPermission: vi.fn(),
        hasAnyPermission: mockHasAnyPermission,
        hasAllPermissions: vi.fn(),
        hasRole: vi.fn(),
      } as any);

      render(
        <BrowserRouter>
          <AuthGuard requiredPermissions={['users:read', 'users:write']}>
            <div>Protected Content</div>
          </AuthGuard>
        </BrowserRouter>
      );

      expect(screen.getByText('Required Access:')).toBeInTheDocument();
      expect(screen.getByText(/Permissions: users:read, users:write/)).toBeInTheDocument();
    });

    it('should display required roles on forbidden page', () => {
      const mockHasRole = vi.fn().mockReturnValue(false);

      vi.mocked(useAuthStore).mockReturnValue({
        isAuthenticated: true,
        hasPermission: vi.fn(),
        hasAnyPermission: vi.fn(),
        hasAllPermissions: vi.fn(),
        hasRole: mockHasRole,
      } as any);

      render(
        <BrowserRouter>
          <AuthGuard requiredRoles={['admin', 'editor']}>
            <div>Protected Content</div>
          </AuthGuard>
        </BrowserRouter>
      );

      expect(screen.getByText('Required Access:')).toBeInTheDocument();
      expect(screen.getByText(/Roles: admin, editor/)).toBeInTheDocument();
    });

    it('should render go back button on forbidden page', () => {
      const mockHasRole = vi.fn().mockReturnValue(false);

      vi.mocked(useAuthStore).mockReturnValue({
        isAuthenticated: true,
        hasPermission: vi.fn(),
        hasAnyPermission: vi.fn(),
        hasAllPermissions: vi.fn(),
        hasRole: mockHasRole,
      } as any);

      render(
        <BrowserRouter>
          <AuthGuard requiredRoles={['admin']}>
            <div>Protected Content</div>
          </AuthGuard>
        </BrowserRouter>
      );

      expect(screen.getByRole('button', { name: /go back/i })).toBeInTheDocument();
      expect(screen.getByRole('link', { name: /go to home/i })).toBeInTheDocument();
    });
  });

  describe('Custom Fallback', () => {
    it('should render custom fallback when provided and unauthorized', () => {
      const mockHasRole = vi.fn().mockReturnValue(false);

      vi.mocked(useAuthStore).mockReturnValue({
        isAuthenticated: true,
        hasPermission: vi.fn(),
        hasAnyPermission: vi.fn(),
        hasAllPermissions: vi.fn(),
        hasRole: mockHasRole,
      } as any);

      render(
        <BrowserRouter>
          <AuthGuard
            requiredRoles={['admin']}
            fallback={<div>Custom Forbidden Message</div>}
          >
            <div>Protected Content</div>
          </AuthGuard>
        </BrowserRouter>
      );

      expect(screen.queryByText('Protected Content')).not.toBeInTheDocument();
      expect(screen.getByText('Custom Forbidden Message')).toBeInTheDocument();
      expect(screen.queryByText('403 - Forbidden')).not.toBeInTheDocument();
    });
  });
});

describe('PublicRoute', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockNavigate.mockClear();
  });

  it('should render children when user is not authenticated', () => {
    vi.mocked(useAuthStore).mockReturnValue(false);

    render(
      <BrowserRouter>
        <PublicRoute>
          <div>Public Content</div>
        </PublicRoute>
      </BrowserRouter>
    );

    expect(screen.getByText('Public Content')).toBeInTheDocument();
  });

  it('should redirect to home when user is authenticated', () => {
    vi.mocked(useAuthStore).mockReturnValue(true);

    render(
      <BrowserRouter>
        <PublicRoute>
          <div>Public Content</div>
        </PublicRoute>
      </BrowserRouter>
    );

    expect(mockNavigate).toHaveBeenCalledWith(
      expect.objectContaining({
        to: '/',
        replace: true,
      })
    );
  });

  it('should redirect to custom path when specified', () => {
    vi.mocked(useAuthStore).mockReturnValue(true);

    render(
      <BrowserRouter>
        <PublicRoute redirectTo="/dashboard">
          <div>Public Content</div>
        </PublicRoute>
      </BrowserRouter>
    );

    expect(mockNavigate).toHaveBeenCalledWith(
      expect.objectContaining({
        to: '/dashboard',
        replace: true,
      })
    );
  });
});
