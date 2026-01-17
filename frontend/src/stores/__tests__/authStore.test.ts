/**
 * AuthStore Unit Tests
 *
 * Tests for authentication store including login, logout, token refresh,
 * permission checking, role checking, and organization switching
 */

import { describe, it, expect, beforeEach, vi, afterEach } from 'vitest';
import { useAuthStore } from '../authStore';
import { authApi } from '../../api/authApi';
import type { TokenResponse } from '../../types/auth';

// Mock the authApi
vi.mock('../../api/authApi', () => ({
  authApi: {
    login: vi.fn(),
    logout: vi.fn(),
    refreshToken: vi.fn(),
  },
}));

describe('AuthStore', () => {
  // Mock data
  const mockTokenResponse: TokenResponse = {
    access_token: 'mock-access-token',
    refresh_token: 'mock-refresh-token',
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
        description: 'Test org description',
        logo_url: null,
        settings: {},
        is_active: true,
        created_at: '2024-01-01T00:00:00Z',
        updated_at: '2024-01-01T00:00:00Z',
      },
      organizations: [
        {
          id: 1,
          name: 'Test Organization',
          slug: 'test-org',
          description: 'Test org description',
          logo_url: null,
          settings: {},
          is_active: true,
          created_at: '2024-01-01T00:00:00Z',
          updated_at: '2024-01-01T00:00:00Z',
        },
        {
          id: 2,
          name: 'Another Organization',
          slug: 'another-org',
          description: 'Another org description',
          logo_url: null,
          settings: {},
          is_active: true,
          created_at: '2024-01-01T00:00:00Z',
          updated_at: '2024-01-01T00:00:00Z',
        },
      ],
    },
  };

  beforeEach(() => {
    // Reset store state before each test
    const store = useAuthStore.getState();
    store.logout();
    vi.clearAllMocks();
    localStorage.clear();
  });

  afterEach(() => {
    vi.clearAllTimers();
  });

  describe('Initial State', () => {
    it('should have correct initial state', () => {
      const state = useAuthStore.getState();

      expect(state.user).toBeNull();
      expect(state.accessToken).toBeNull();
      expect(state.refreshToken).toBeNull();
      expect(state.isAuthenticated).toBe(false);
      expect(state.isLoading).toBe(false);
      expect(state.error).toBeNull();
      expect(state.currentOrganization).toBeNull();
      expect(state.organizations).toEqual([]);
    });
  });

  describe('Login', () => {
    it('should login successfully and update state', async () => {
      vi.mocked(authApi.login).mockResolvedValue(mockTokenResponse);

      const store = useAuthStore.getState();
      await store.login({ username: 'testuser', password: 'password' });

      const state = useAuthStore.getState();
      expect(state.isAuthenticated).toBe(true);
      expect(state.user).toEqual(mockTokenResponse.user);
      expect(state.accessToken).toBe(mockTokenResponse.access_token);
      expect(state.refreshToken).toBe(mockTokenResponse.refresh_token);
      expect(state.currentOrganization).toEqual(mockTokenResponse.user.current_organization);
      expect(state.organizations).toEqual(mockTokenResponse.user.organizations);
      expect(state.isLoading).toBe(false);
      expect(state.error).toBeNull();
    });

    it('should store tokens in localStorage on successful login', async () => {
      vi.mocked(authApi.login).mockResolvedValue(mockTokenResponse);

      const store = useAuthStore.getState();
      await store.login({ username: 'testuser', password: 'password' });

      expect(localStorage.setItem).toHaveBeenCalledWith('auth_token', mockTokenResponse.access_token);
      expect(localStorage.setItem).toHaveBeenCalledWith('refresh_token', mockTokenResponse.refresh_token);
    });

    it('should handle login failure', async () => {
      const errorMessage = 'Invalid credentials';
      vi.mocked(authApi.login).mockRejectedValue({
        response: { data: { detail: errorMessage } },
      });

      const store = useAuthStore.getState();

      await expect(store.login({ username: 'testuser', password: 'wrong' })).rejects.toThrow();

      const state = useAuthStore.getState();
      expect(state.isAuthenticated).toBe(false);
      expect(state.error).toBe(errorMessage);
      expect(state.user).toBeNull();
      expect(state.isLoading).toBe(false);
    });

    it('should set isLoading to true during login', async () => {
      let resolveLogin: (value: TokenResponse) => void;
      const loginPromise = new Promise<TokenResponse>((resolve) => {
        resolveLogin = resolve;
      });
      vi.mocked(authApi.login).mockReturnValue(loginPromise);

      const store = useAuthStore.getState();
      const loginAction = store.login({ username: 'testuser', password: 'password' });

      // Check loading state immediately
      expect(useAuthStore.getState().isLoading).toBe(true);

      // Resolve the promise
      resolveLogin!(mockTokenResponse);
      await loginAction;

      expect(useAuthStore.getState().isLoading).toBe(false);
    });
  });

  describe('Logout', () => {
    beforeEach(async () => {
      // Login first
      vi.mocked(authApi.login).mockResolvedValue(mockTokenResponse);
      const store = useAuthStore.getState();
      await store.login({ username: 'testuser', password: 'password' });
    });

    it('should logout successfully and clear state', async () => {
      vi.mocked(authApi.logout).mockResolvedValue();

      const store = useAuthStore.getState();
      await store.logout();

      const state = useAuthStore.getState();
      expect(state.isAuthenticated).toBe(false);
      expect(state.user).toBeNull();
      expect(state.accessToken).toBeNull();
      expect(state.refreshToken).toBeNull();
      expect(state.currentOrganization).toBeNull();
      expect(state.organizations).toEqual([]);
      expect(state.error).toBeNull();
    });

    it('should clear tokens from localStorage on logout', async () => {
      vi.mocked(authApi.logout).mockResolvedValue();

      const store = useAuthStore.getState();
      await store.logout();

      expect(localStorage.removeItem).toHaveBeenCalledWith('auth_token');
      expect(localStorage.removeItem).toHaveBeenCalledWith('refresh_token');
    });

    it('should clear state even if logout API call fails', async () => {
      vi.mocked(authApi.logout).mockRejectedValue(new Error('Network error'));

      const store = useAuthStore.getState();
      await store.logout();

      const state = useAuthStore.getState();
      expect(state.isAuthenticated).toBe(false);
      expect(state.user).toBeNull();
    });
  });

  describe('Refresh Token', () => {
    beforeEach(async () => {
      // Login first
      vi.mocked(authApi.login).mockResolvedValue(mockTokenResponse);
      const store = useAuthStore.getState();
      await store.login({ username: 'testuser', password: 'password' });
    });

    it('should refresh access token successfully', async () => {
      const newTokenResponse: TokenResponse = {
        ...mockTokenResponse,
        access_token: 'new-access-token',
        refresh_token: 'new-refresh-token',
      };
      vi.mocked(authApi.refreshToken).mockResolvedValue(newTokenResponse);

      const store = useAuthStore.getState();
      await store.refreshAccessToken();

      const state = useAuthStore.getState();
      expect(state.accessToken).toBe('new-access-token');
      expect(state.refreshToken).toBe('new-refresh-token');
    });

    it('should update tokens in localStorage after refresh', async () => {
      const newTokenResponse: TokenResponse = {
        ...mockTokenResponse,
        access_token: 'new-access-token',
        refresh_token: 'new-refresh-token',
      };
      vi.mocked(authApi.refreshToken).mockResolvedValue(newTokenResponse);

      const store = useAuthStore.getState();
      await store.refreshAccessToken();

      expect(localStorage.setItem).toHaveBeenCalledWith('auth_token', 'new-access-token');
      expect(localStorage.setItem).toHaveBeenCalledWith('refresh_token', 'new-refresh-token');
    });

    it('should throw error if no refresh token available', async () => {
      const store = useAuthStore.getState();
      // Clear refresh token
      await store.logout();

      await expect(store.refreshAccessToken()).rejects.toThrow();
    });

    it('should logout on refresh failure', async () => {
      vi.mocked(authApi.refreshToken).mockRejectedValue(new Error('Invalid refresh token'));
      vi.mocked(authApi.logout).mockResolvedValue();

      const store = useAuthStore.getState();
      await expect(store.refreshAccessToken()).rejects.toThrow();

      const state = useAuthStore.getState();
      expect(state.isAuthenticated).toBe(false);
      expect(state.user).toBeNull();
    });
  });

  describe('Permission Checking', () => {
    beforeEach(async () => {
      vi.mocked(authApi.login).mockResolvedValue(mockTokenResponse);
      const store = useAuthStore.getState();
      await store.login({ username: 'testuser', password: 'password' });
    });

    it('should check if user has specific permission', () => {
      const store = useAuthStore.getState();

      expect(store.hasPermission('users:read')).toBe(true);
      expect(store.hasPermission('users:write')).toBe(true);
      expect(store.hasPermission('roles:read')).toBe(true);
      expect(store.hasPermission('roles:write')).toBe(false);
    });

    it('should return false for permission check when not authenticated', async () => {
      const store = useAuthStore.getState();
      await store.logout();

      // Get fresh state after logout
      const newState = useAuthStore.getState();
      expect(newState.hasPermission('users:read')).toBe(false);
    });

    it('should support wildcard permissions', () => {
      const storeWithWildcard = {
        ...mockTokenResponse,
        user: {
          ...mockTokenResponse.user,
          permissions: ['users:*', 'roles:read'],
        },
      };
      vi.mocked(authApi.login).mockResolvedValue(storeWithWildcard);

      const store = useAuthStore.getState();
      store.logout();
      store.login({ username: 'testuser', password: 'password' }).then(() => {
        expect(store.hasPermission('users:read')).toBe(true);
        expect(store.hasPermission('users:write')).toBe(true);
        expect(store.hasPermission('users:delete')).toBe(true);
        expect(store.hasPermission('roles:write')).toBe(false);
      });
    });

    it('should support global wildcard permission', async () => {
      const storeWithGlobalWildcard = {
        ...mockTokenResponse,
        user: {
          ...mockTokenResponse.user,
          permissions: ['*'],
        },
      };
      vi.mocked(authApi.login).mockResolvedValue(storeWithGlobalWildcard);

      const store = useAuthStore.getState();
      await store.logout();
      await store.login({ username: 'testuser', password: 'password' });

      expect(store.hasPermission('users:read')).toBe(true);
      expect(store.hasPermission('roles:write')).toBe(true);
      expect(store.hasPermission('any:permission')).toBe(true);
    });

    it('should check if user has any of specified permissions', () => {
      const store = useAuthStore.getState();

      expect(store.hasAnyPermission(['users:read', 'users:write'])).toBe(true);
      expect(store.hasAnyPermission(['roles:write', 'orgs:write'])).toBe(false);
      expect(store.hasAnyPermission(['users:read', 'roles:write'])).toBe(true);
    });

    it('should check if user has all specified permissions', () => {
      const store = useAuthStore.getState();

      expect(store.hasAllPermissions(['users:read', 'users:write'])).toBe(true);
      expect(store.hasAllPermissions(['users:read', 'roles:write'])).toBe(false);
      expect(store.hasAllPermissions(['users:read', 'roles:read'])).toBe(true);
    });
  });

  describe('Role Checking', () => {
    beforeEach(async () => {
      vi.mocked(authApi.login).mockResolvedValue(mockTokenResponse);
      const store = useAuthStore.getState();
      await store.login({ username: 'testuser', password: 'password' });
    });

    it('should check if user has specific role', () => {
      const store = useAuthStore.getState();
      expect(store.hasRole('admin')).toBe(true);
      expect(store.hasRole('user')).toBe(true);
      // Admin role grants access to all roles, so superadmin also returns true
      expect(store.hasRole('superadmin')).toBe(true);
    });

    it('should return false for role check when not authenticated', async () => {
      const store = useAuthStore.getState();
      await store.logout();

      // Get fresh state after logout
      const newState = useAuthStore.getState();
      expect(newState.hasRole('admin')).toBe(false);
    });

    it('should grant access to admin for any role check', async () => {
      const adminResponse = {
        ...mockTokenResponse,
        user: {
          ...mockTokenResponse.user,
          roles: ['admin'],
        },
      };
      vi.mocked(authApi.login).mockResolvedValue(adminResponse);

      const store = useAuthStore.getState();
      await store.logout();
      await store.login({ username: 'admin', password: 'password' });

      // Get state after login
      const newState = useAuthStore.getState();
      expect(newState.hasRole('user')).toBe(true);
      expect(newState.hasRole('editor')).toBe(true);
      expect(newState.hasRole('any-role')).toBe(true);
    });
  });

  describe('Organization Switching', () => {
    beforeEach(async () => {
      vi.mocked(authApi.login).mockResolvedValue(mockTokenResponse);
      const store = useAuthStore.getState();
      await store.login({ username: 'testuser', password: 'password' });
    });

    it('should switch to another organization successfully', async () => {
      const store = useAuthStore.getState();
      await store.switchOrganization(2);

      const state = useAuthStore.getState();
      expect(state.currentOrganization?.id).toBe(2);
      expect(state.currentOrganization?.name).toBe('Another Organization');
    });

    it('should throw error when switching to non-existent organization', async () => {
      const store = useAuthStore.getState();

      await expect(store.switchOrganization(999)).rejects.toThrow('Organization not found');
    });

    it('should set error state when organization switch fails', async () => {
      const store = useAuthStore.getState();

      try {
        await store.switchOrganization(999);
      } catch (error) {
        // Expected error
      }

      const state = useAuthStore.getState();
      expect(state.error).toBe('Organization not found');
    });
  });

  describe('User Update', () => {
    it('should update user data', async () => {
      vi.mocked(authApi.login).mockResolvedValue(mockTokenResponse);
      const store = useAuthStore.getState();
      await store.login({ username: 'testuser', password: 'password' });

      const updatedUser = {
        ...mockTokenResponse.user,
        full_name: 'Updated Name',
        email: 'updated@example.com',
      };

      store.updateUser(updatedUser);

      const state = useAuthStore.getState();
      expect(state.user?.full_name).toBe('Updated Name');
      expect(state.user?.email).toBe('updated@example.com');
    });
  });

  describe('Error Handling', () => {
    it('should set error message', () => {
      const store = useAuthStore.getState();
      store.setError('Test error message');

      expect(useAuthStore.getState().error).toBe('Test error message');
    });

    it('should clear error message', () => {
      const store = useAuthStore.getState();
      store.setError('Test error message');
      store.clearError();

      expect(useAuthStore.getState().error).toBeNull();
    });
  });
});
