/**
 * Authentication API Client
 *
 * Handles all authentication-related API calls
 */

import apiClient from '../core/http';
import type {
  LoginRequest,
  RegisterRequest,
  TokenResponse,
  RefreshTokenRequest,
  ChangePasswordRequest,
} from '../types/auth';

const AUTH_BASE_URL = '/api/v1/auth';

export const authApi = {
  /**
   * Login with username and password
   */
  async login(credentials: LoginRequest): Promise<TokenResponse> {
    return apiClient.post<TokenResponse>(
      `${AUTH_BASE_URL}/login`,
      credentials
    );
  },

  /**
   * Register a new user
   */
  async register(data: RegisterRequest): Promise<TokenResponse> {
    return apiClient.post<TokenResponse>(
      `${AUTH_BASE_URL}/register`,
      data
    );
  },

  /**
   * Logout current user
   */
  async logout(): Promise<void> {
    await apiClient.post(`${AUTH_BASE_URL}/logout`);
  },

  /**
   * Refresh access token using refresh token
   */
  async refreshToken(request: RefreshTokenRequest): Promise<TokenResponse> {
    return apiClient.post<TokenResponse>(
      `${AUTH_BASE_URL}/refresh`,
      request
    );
  },

  /**
   * Change user password
   */
  async changePassword(request: ChangePasswordRequest): Promise<{ message: string }> {
    return apiClient.post<{ message: string }>(
      `${AUTH_BASE_URL}/change-password`,
      request
    );
  },
};
