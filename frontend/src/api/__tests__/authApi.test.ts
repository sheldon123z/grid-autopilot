/**
 * AuthApi Unit Tests
 *
 * Tests for authentication API client methods
 */

import { describe, it, expect, beforeEach, vi } from 'vitest';
import { authApi } from '../authApi';
import apiClient from '../../core/http';
import type { LoginRequest, TokenResponse, ChangePasswordRequest } from '../../types/auth';

// Mock the HTTP client
vi.mock('../../core/http', () => ({
  default: {
    post: vi.fn(),
  },
}));

describe('AuthApi', () => {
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
      roles: ['admin'],
      permissions: ['users:read', 'users:write'],
      current_organization: {
        id: 1,
        name: 'Test Organization',
        slug: 'test-org',
        description: null,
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
  });

  describe('login', () => {
    it('should call POST /api/v1/auth/login with credentials', async () => {
      const credentials: LoginRequest = {
        username: 'testuser',
        password: 'password123',
      };

      vi.mocked(apiClient.post).mockResolvedValue(mockTokenResponse);

      const result = await authApi.login(credentials);

      expect(apiClient.post).toHaveBeenCalledWith(
        '/api/v1/auth/login',
        credentials
      );
      expect(result).toEqual(mockTokenResponse);
    });

    it('should include organization_slug if provided', async () => {
      const credentials: LoginRequest = {
        username: 'testuser',
        password: 'password123',
        organization_slug: 'test-org',
      };

      vi.mocked(apiClient.post).mockResolvedValue(mockTokenResponse);

      await authApi.login(credentials);

      expect(apiClient.post).toHaveBeenCalledWith(
        '/api/v1/auth/login',
        credentials
      );
    });

    it('should throw error on login failure', async () => {
      const credentials: LoginRequest = {
        username: 'testuser',
        password: 'wrong-password',
      };

      const error = new Error('Invalid credentials');
      vi.mocked(apiClient.post).mockRejectedValue(error);

      await expect(authApi.login(credentials)).rejects.toThrow('Invalid credentials');
    });
  });

  describe('logout', () => {
    it('should call POST /api/v1/auth/logout', async () => {
      vi.mocked(apiClient.post).mockResolvedValue(undefined);

      await authApi.logout();

      expect(apiClient.post).toHaveBeenCalledWith('/api/v1/auth/logout');
    });

    it('should handle logout errors gracefully', async () => {
      const error = new Error('Network error');
      vi.mocked(apiClient.post).mockRejectedValue(error);

      await expect(authApi.logout()).rejects.toThrow('Network error');
    });
  });

  describe('refreshToken', () => {
    it('should call POST /api/v1/auth/refresh with refresh token', async () => {
      const request = { refresh_token: 'mock-refresh-token' };
      vi.mocked(apiClient.post).mockResolvedValue(mockTokenResponse);

      const result = await authApi.refreshToken(request);

      expect(apiClient.post).toHaveBeenCalledWith(
        '/api/v1/auth/refresh',
        request
      );
      expect(result).toEqual(mockTokenResponse);
    });

    it('should throw error on invalid refresh token', async () => {
      const request = { refresh_token: 'invalid-token' };
      const error = new Error('Invalid refresh token');
      vi.mocked(apiClient.post).mockRejectedValue(error);

      await expect(authApi.refreshToken(request)).rejects.toThrow('Invalid refresh token');
    });
  });

  describe('changePassword', () => {
    it('should call POST /api/v1/auth/change-password with password data', async () => {
      const request: ChangePasswordRequest = {
        old_password: 'oldPassword123',
        new_password: 'newPassword456',
      };
      const response = { message: 'Password changed successfully' };

      vi.mocked(apiClient.post).mockResolvedValue(response);

      const result = await authApi.changePassword(request);

      expect(apiClient.post).toHaveBeenCalledWith(
        '/api/v1/auth/change-password',
        request
      );
      expect(result).toEqual(response);
    });

    it('should throw error on password change failure', async () => {
      const request: ChangePasswordRequest = {
        old_password: 'wrong-old-password',
        new_password: 'newPassword456',
      };
      const error = new Error('Current password is incorrect');
      vi.mocked(apiClient.post).mockRejectedValue(error);

      await expect(authApi.changePassword(request)).rejects.toThrow('Current password is incorrect');
    });
  });
});
