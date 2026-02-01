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
  UserProfile,
  UserProfileUpdate,
  AvatarUploadResponse,
} from '../types/auth';

const AUTH_BASE_URL = '/v1/auth';
const USER_BASE_URL = '/v1/users';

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

  /**
   * Get current user profile
   */
  async getProfile(): Promise<UserProfile> {
    return apiClient.get<UserProfile>(`${USER_BASE_URL}/me/profile`);
  },

  /**
   * Update current user profile
   */
  async updateProfile(data: UserProfileUpdate): Promise<UserProfile> {
    return apiClient.put<UserProfile>(`${USER_BASE_URL}/me/profile`, data);
  },

  /**
   * Upload user avatar
   */
  async uploadAvatar(file: File): Promise<AvatarUploadResponse> {
    const formData = new FormData();
    formData.append('file', file);
    return apiClient.postForm<AvatarUploadResponse>(
      `${USER_BASE_URL}/me/avatar`,
      formData
    );
  },
};
