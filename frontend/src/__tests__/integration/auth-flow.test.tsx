/**
 * Authentication Flow Integration Tests
 *
 * End-to-end tests for complete authentication workflows
 */

import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { LoginPage } from '../../pages/auth/LoginPage';
import { AuthGuard } from '../../components/auth/AuthGuard';
import { useAuthStore } from '../../stores/authStore';
import { authApi } from '../../api/authApi';
import type { TokenResponse } from '../../types/auth';

// Mock the auth API
vi.mock('../../api/authApi', () => ({
  authApi: {
    login: vi.fn(),
    logout: vi.fn(),
    refreshToken: vi.fn(),
  },
}));

const mockNavigate = vi.fn();
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom');
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  };
});

describe('Authentication Flow Integration Tests', () => {
  const mockTokenResponse: TokenResponse = {
    access_token: 'test-access-token',
    refresh_token: 'test-refresh-token',
    token_type: 'Bearer',
    expires_in: 3600,
    user: {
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
      roles: ['admin', 'user'],
      permissions: ['users:read', 'users:write', 'roles:read'],
      current_organization: {
        id: 1,
        name: 'Test Organization',
        slug: 'test-org',
        description: 'Test org',
        logo_url: null,
        settings: {},
        is_active: true,
        created_at: '2024-01-01T00:00:00Z',
        updated_at: '2024-01-01T00:00:00Z',
      },
      organizations: [],
    },
  };

  beforeEach(() => {
    vi.clearAllMocks();
    mockNavigate.mockClear();
    localStorage.clear();

    // Reset auth store
    const store = useAuthStore.getState();
    store.logout();
  });

  describe('Complete Login Flow', () => {
    it('should complete full login flow from form submission to navigation', async () => {
      vi.mocked(authApi.login).mockResolvedValue(mockTokenResponse);

      // Render login page
      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      // Fill in the form
      const usernameInput = screen.getByLabelText(/username/i);
      const passwordInput = screen.getByLabelText(/password/i);

      fireEvent.change(usernameInput, { target: { value: 'testuser' } });
      fireEvent.change(passwordInput, { target: { value: 'password123' } });

      // Submit the form
      const submitButton = screen.getByRole('button', { name: /sign in/i });
      fireEvent.click(submitButton);

      // Wait for login to complete
      await waitFor(() => {
        expect(authApi.login).toHaveBeenCalledWith({
          username: 'testuser',
          password: 'password123',
          organization_slug: undefined,
        });
      });

      // Check that store was updated
      const state = useAuthStore.getState();
      expect(state.isAuthenticated).toBe(true);
      expect(state.user).toEqual(mockTokenResponse.user);
      expect(state.accessToken).toBe(mockTokenResponse.access_token);
      expect(state.refreshToken).toBe(mockTokenResponse.refresh_token);

      // Check that tokens were stored in localStorage
      expect(localStorage.setItem).toHaveBeenCalledWith('auth_token', mockTokenResponse.access_token);
      expect(localStorage.setItem).toHaveBeenCalledWith('refresh_token', mockTokenResponse.refresh_token);

      // Check navigation occurred
      await waitFor(() => {
        expect(mockNavigate).toHaveBeenCalledWith('/', { replace: true });
      });
    });

    it('should handle login failure and display error', async () => {
      const errorMessage = 'Invalid username or password';
      vi.mocked(authApi.login).mockRejectedValue({
        response: { data: { detail: errorMessage } },
      });

      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      // Fill in the form
      const usernameInput = screen.getByLabelText(/username/i);
      const passwordInput = screen.getByLabelText(/password/i);

      fireEvent.change(usernameInput, { target: { value: 'testuser' } });
      fireEvent.change(passwordInput, { target: { value: 'wrongpassword' } });

      // Submit the form
      const submitButton = screen.getByRole('button', { name: /sign in/i });
      fireEvent.click(submitButton);

      // Wait for error to be displayed
      await waitFor(() => {
        expect(screen.getByText('Login Failed')).toBeInTheDocument();
        expect(screen.getByText(errorMessage)).toBeInTheDocument();
      });

      // Verify store state
      const state = useAuthStore.getState();
      expect(state.isAuthenticated).toBe(false);
      expect(state.error).toBe(errorMessage);

      // Verify no navigation occurred
      expect(mockNavigate).not.toHaveBeenCalled();
    });
  });

  describe('Protected Route Access', () => {
    it('should allow access to protected route when authenticated', async () => {
      // Login first
      vi.mocked(authApi.login).mockResolvedValue(mockTokenResponse);

      const store = useAuthStore.getState();
      await store.login({ username: 'testuser', password: 'password123' });

      // Render protected content
      const ProtectedComponent = () => (
        <AuthGuard>
          <div>Protected Content</div>
        </AuthGuard>
      );

      render(
        <BrowserRouter>
          <ProtectedComponent />
        </BrowserRouter>
      );

      expect(screen.getByText('Protected Content')).toBeInTheDocument();
    });

    it('should redirect to login when accessing protected route unauthenticated', () => {
      const ProtectedComponent = () => (
        <AuthGuard>
          <div>Protected Content</div>
        </AuthGuard>
      );

      render(
        <BrowserRouter>
          <ProtectedComponent />
        </BrowserRouter>
      );

      expect(screen.queryByText('Protected Content')).not.toBeInTheDocument();
    });
  });

  describe('Permission-based Access', () => {
    it('should grant access when user has required permissions', async () => {
      vi.mocked(authApi.login).mockResolvedValue(mockTokenResponse);

      const store = useAuthStore.getState();
      await store.login({ username: 'testuser', password: 'password123' });

      const ProtectedComponent = () => (
        <AuthGuard requiredPermissions={['users:read']}>
          <div>Users Page</div>
        </AuthGuard>
      );

      render(
        <BrowserRouter>
          <ProtectedComponent />
        </BrowserRouter>
      );

      expect(screen.getByText('Users Page')).toBeInTheDocument();
    });

    it('should deny access when user lacks required permissions', async () => {
      vi.mocked(authApi.login).mockResolvedValue(mockTokenResponse);

      const store = useAuthStore.getState();
      await store.login({ username: 'testuser', password: 'password123' });

      const ProtectedComponent = () => (
        <AuthGuard requiredPermissions={['admin:write']}>
          <div>Admin Page</div>
        </AuthGuard>
      );

      render(
        <BrowserRouter>
          <ProtectedComponent />
        </BrowserRouter>
      );

      expect(screen.queryByText('Admin Page')).not.toBeInTheDocument();
      expect(screen.getByText('403 - Forbidden')).toBeInTheDocument();
    });
  });

  describe('Role-based Access', () => {
    it('should grant access when user has required role', async () => {
      vi.mocked(authApi.login).mockResolvedValue(mockTokenResponse);

      const store = useAuthStore.getState();
      await store.login({ username: 'testuser', password: 'password123' });

      const ProtectedComponent = () => (
        <AuthGuard requiredRoles={['admin']}>
          <div>Admin Dashboard</div>
        </AuthGuard>
      );

      render(
        <BrowserRouter>
          <ProtectedComponent />
        </BrowserRouter>
      );

      expect(screen.getByText('Admin Dashboard')).toBeInTheDocument();
    });

    it('should deny access when user lacks required role', async () => {
      const userResponse = {
        ...mockTokenResponse,
        user: {
          ...mockTokenResponse.user,
          roles: ['user'], // Only user role, not admin
        },
      };

      vi.mocked(authApi.login).mockResolvedValue(userResponse);

      const store = useAuthStore.getState();
      await store.login({ username: 'testuser', password: 'password123' });

      const ProtectedComponent = () => (
        <AuthGuard requiredRoles={['admin']}>
          <div>Admin Dashboard</div>
        </AuthGuard>
      );

      render(
        <BrowserRouter>
          <ProtectedComponent />
        </BrowserRouter>
      );

      expect(screen.queryByText('Admin Dashboard')).not.toBeInTheDocument();
      expect(screen.getByText('403 - Forbidden')).toBeInTheDocument();
    });
  });

  describe('Logout Flow', () => {
    it('should complete full logout flow', async () => {
      // Login first
      vi.mocked(authApi.login).mockResolvedValue(mockTokenResponse);
      vi.mocked(authApi.logout).mockResolvedValue();

      const store = useAuthStore.getState();
      await store.login({ username: 'testuser', password: 'password123' });

      // Verify logged in
      expect(useAuthStore.getState().isAuthenticated).toBe(true);

      // Logout
      await store.logout();

      // Verify logged out
      const state = useAuthStore.getState();
      expect(state.isAuthenticated).toBe(false);
      expect(state.user).toBeNull();
      expect(state.accessToken).toBeNull();
      expect(state.refreshToken).toBeNull();

      // Verify tokens cleared from localStorage
      expect(localStorage.removeItem).toHaveBeenCalledWith('auth_token');
      expect(localStorage.removeItem).toHaveBeenCalledWith('refresh_token');
    });
  });

  describe('Token Refresh Flow', () => {
    it('should refresh access token successfully', async () => {
      // Login first
      vi.mocked(authApi.login).mockResolvedValue(mockTokenResponse);

      const store = useAuthStore.getState();
      await store.login({ username: 'testuser', password: 'password123' });

      // Mock refresh token response
      const refreshedTokenResponse: TokenResponse = {
        ...mockTokenResponse,
        access_token: 'new-access-token',
        refresh_token: 'new-refresh-token',
      };

      vi.mocked(authApi.refreshToken).mockResolvedValue(refreshedTokenResponse);

      // Refresh token
      await store.refreshAccessToken();

      // Verify tokens updated
      const state = useAuthStore.getState();
      expect(state.accessToken).toBe('new-access-token');
      expect(state.refreshToken).toBe('new-refresh-token');

      // Verify localStorage updated
      expect(localStorage.setItem).toHaveBeenCalledWith('auth_token', 'new-access-token');
      expect(localStorage.setItem).toHaveBeenCalledWith('refresh_token', 'new-refresh-token');
    });

    it('should logout on refresh token failure', async () => {
      // Login first
      vi.mocked(authApi.login).mockResolvedValue(mockTokenResponse);

      const store = useAuthStore.getState();
      await store.login({ username: 'testuser', password: 'password123' });

      // Mock refresh failure
      vi.mocked(authApi.refreshToken).mockRejectedValue(new Error('Invalid refresh token'));
      vi.mocked(authApi.logout).mockResolvedValue();

      // Attempt refresh (should fail and logout)
      await expect(store.refreshAccessToken()).rejects.toThrow();

      // Verify logged out
      const state = useAuthStore.getState();
      expect(state.isAuthenticated).toBe(false);
      expect(state.user).toBeNull();
    });
  });

  describe('Organization Switching', () => {
    it('should switch organization successfully', async () => {
      const responseWithMultipleOrgs: TokenResponse = {
        ...mockTokenResponse,
        user: {
          ...mockTokenResponse.user,
          organizations: [
            {
              id: 1,
              name: 'Org 1',
              slug: 'org-1',
              description: null,
              logo_url: null,
              settings: {},
              is_active: true,
              created_at: '2024-01-01T00:00:00Z',
              updated_at: '2024-01-01T00:00:00Z',
            },
            {
              id: 2,
              name: 'Org 2',
              slug: 'org-2',
              description: null,
              logo_url: null,
              settings: {},
              is_active: true,
              created_at: '2024-01-01T00:00:00Z',
              updated_at: '2024-01-01T00:00:00Z',
            },
          ],
        },
      };

      vi.mocked(authApi.login).mockResolvedValue(responseWithMultipleOrgs);

      const store = useAuthStore.getState();
      await store.login({ username: 'testuser', password: 'password123' });

      // Switch organization
      await store.switchOrganization(2);

      // Verify organization switched
      const state = useAuthStore.getState();
      expect(state.currentOrganization?.id).toBe(2);
      expect(state.currentOrganization?.name).toBe('Org 2');
    });
  });
});
