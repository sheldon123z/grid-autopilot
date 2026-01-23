/**
 * Authentication Store
 *
 * Manages authentication state including user, tokens, organizations, and permissions
 * Uses Zustand with persist middleware for token storage
 */

import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { AuthState, LoginRequest, RegisterRequest, UserResponse, Organization } from '../types/auth';
import { authApi } from '../api/authApi';

// Token refresh timer
let refreshTimer: NodeJS.Timeout | null = null;

// Helper function to decode JWT and get expiration
function getTokenExpiration(token: string): number | null {
  try {
    const payload = JSON.parse(atob(token.split('.')[1]));
    return payload.exp * 1000; // Convert to milliseconds
  } catch {
    return null;
  }
}

// Helper function to schedule token refresh (5 minutes before expiration)
function scheduleTokenRefresh(token: string, refreshFn: () => Promise<void>): void {
  if (refreshTimer) {
    clearTimeout(refreshTimer);
  }

  const expiration = getTokenExpiration(token);
  if (!expiration) return;

  const now = Date.now();
  const timeUntilRefresh = expiration - now - 5 * 60 * 1000; // 5 minutes before expiration

  if (timeUntilRefresh > 0) {
    refreshTimer = setTimeout(() => {
      refreshFn().catch(console.error);
    }, timeUntilRefresh);
  }
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      // Initial state
      user: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,
      isLoading: false,
      error: null,
      currentOrganization: null,
      organizations: [],

      // Login action
      login: async (credentials: LoginRequest) => {
        set({ isLoading: true, error: null });
        try {
          const response = await authApi.login(credentials);

          set({
            user: response.user,
            accessToken: response.access_token,
            refreshToken: response.refresh_token,
            isAuthenticated: true,
            isLoading: false,
            currentOrganization: response.user.current_organization,
            organizations: response.user.organizations,
            error: null,
          });

          // Store tokens in localStorage
          localStorage.setItem('auth_token', response.access_token);
          localStorage.setItem('refresh_token', response.refresh_token);

          // Schedule token refresh
          scheduleTokenRefresh(response.access_token, get().refreshAccessToken);
        } catch (error: any) {
          const errorMessage = error.response?.data?.detail || error.message || 'Login failed';
          set({
            isLoading: false,
            error: errorMessage,
            isAuthenticated: false,
          });
          throw error;
        }
      },

      // Register action
      register: async (data: RegisterRequest) => {
        set({ isLoading: true, error: null });
        try {
          const response = await authApi.register(data);

          set({
            user: response.user,
            accessToken: response.access_token,
            refreshToken: response.refresh_token,
            isAuthenticated: true,
            isLoading: false,
            currentOrganization: response.user.current_organization,
            organizations: response.user.organizations,
            error: null,
          });

          // Store tokens in localStorage
          localStorage.setItem('auth_token', response.access_token);
          localStorage.setItem('refresh_token', response.refresh_token);

          // Schedule token refresh
          scheduleTokenRefresh(response.access_token, get().refreshAccessToken);
        } catch (error: any) {
          const errorMessage = error.response?.data?.message || error.response?.data?.detail || error.message || 'Registration failed';
          set({
            isLoading: false,
            error: errorMessage,
            isAuthenticated: false,
          });
          throw error;
        }
      },

      // Logout action
      logout: async () => {
        try {
          await authApi.logout();
        } catch (error) {
          console.error('Logout API call failed:', error);
        } finally {
          // Clear timer
          if (refreshTimer) {
            clearTimeout(refreshTimer);
            refreshTimer = null;
          }

          // Clear state
          set({
            user: null,
            accessToken: null,
            refreshToken: null,
            isAuthenticated: false,
            currentOrganization: null,
            organizations: [],
            error: null,
          });

          // Clear localStorage
          localStorage.removeItem('auth_token');
          localStorage.removeItem('refresh_token');
        }
      },

      // Refresh access token
      refreshAccessToken: async () => {
        const { refreshToken } = get();
        if (!refreshToken) {
          throw new Error('No refresh token available');
        }

        try {
          const response = await authApi.refreshToken({ refresh_token: refreshToken });

          set({
            accessToken: response.access_token,
            refreshToken: response.refresh_token,
          });

          // Update localStorage
          localStorage.setItem('auth_token', response.access_token);
          localStorage.setItem('refresh_token', response.refresh_token);

          // Schedule next refresh
          scheduleTokenRefresh(response.access_token, get().refreshAccessToken);
        } catch (error) {
          console.error('Token refresh failed:', error);
          // Force logout on refresh failure
          await get().logout();
          throw error;
        }
      },

      // Switch organization
      switchOrganization: async (orgId: number) => {
        set({ isLoading: true, error: null });
        try {
          const { organizations, user } = get();
          const newOrg = organizations.find(org => org.id === orgId);

          if (!newOrg) {
            throw new Error('Organization not found');
          }

          // Update current organization
          set({
            currentOrganization: newOrg,
            isLoading: false,
          });

          // Optionally: fetch updated permissions for new organization
          // This would require a backend API call to get user's permissions in the new org
          // For now, we'll assume permissions are already in the user object
        } catch (error: any) {
          const errorMessage = error.message || 'Failed to switch organization';
          set({
            isLoading: false,
            error: errorMessage,
          });
          throw error;
        }
      },

      // Update user
      updateUser: (user: UserResponse) => {
        set({
          user,
          currentOrganization: user.current_organization,
          organizations: user.organizations,
        });
      },

      // Set error
      setError: (error: string | null) => {
        set({ error });
      },

      // Clear error
      clearError: () => {
        set({ error: null });
      },

      // Check if user has specific permission
      hasPermission: (permission: string): boolean => {
        const { user } = get();
        if (!user || !user.permissions) return false;

        // Check for wildcard permissions (e.g., "*" or "resource:*")
        if (user.permissions.includes('*')) return true;

        const [resource, action] = permission.split(':');
        const wildcardPermission = `${resource}:*`;

        return user.permissions.includes(permission) ||
               user.permissions.includes(wildcardPermission);
      },

      // Check if user has any of the specified permissions
      hasAnyPermission: (permissions: string[]): boolean => {
        const { hasPermission } = get();
        return permissions.some(permission => hasPermission(permission));
      },

      // Check if user has all specified permissions
      hasAllPermissions: (permissions: string[]): boolean => {
        const { hasPermission } = get();
        return permissions.every(permission => hasPermission(permission));
      },

      // Check if user has specific role
      hasRole: (role: string): boolean => {
        const { user } = get();
        if (!user || !user.roles) return false;

        return user.roles.includes(role) || user.roles.includes('admin');
      },
    }),
    {
      name: 'auth-storage',
      // Only persist tokens and basic user info
      partialize: (state) => ({
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        user: state.user,
        currentOrganization: state.currentOrganization,
        organizations: state.organizations,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
);

// Initialize token refresh on app load
if (typeof window !== 'undefined') {
  const token = localStorage.getItem('auth_token');
  if (token) {
    const store = useAuthStore.getState();
    scheduleTokenRefresh(token, store.refreshAccessToken);
  }
}
