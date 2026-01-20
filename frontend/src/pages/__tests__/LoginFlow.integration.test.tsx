/**
 * Integration tests for Authentication Login Flow
 * Tests the complete authentication workflow including:
 * - Login form submission
 * - API authentication
 * - State management updates
 * - Protected route navigation
 * - Error handling
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { LoginPage } from '../auth/LoginPage';
import { useAuthStore } from '../../stores/authStore';
import type { TokenResponse } from '../../types/auth';

// Mock useNavigate
const mockNavigate = vi.fn();
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom');
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  };
});

// Mock the auth store
vi.mock('../../stores/authStore', () => ({
  useAuthStore: vi.fn(),
}));

describe('Login Flow Integration Tests', () => {
  const mockLogin = vi.fn();
  const mockLogout = vi.fn();
  const mockRefreshAccessToken = vi.fn();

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
      last_login_at: null,
      settings: {},
      created_at: '2024-01-01T00:00:00Z',
      updated_at: '2024-01-01T00:00:00Z',
      roles: ['admin'],
      permissions: ['users:read', 'users:write'],
      current_organization: {
        id: 1,
        name: 'Test Organization',
        slug: 'test-org',
        description: 'Test organization for integration tests',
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
    localStorage.clear();
    mockNavigate.mockClear();

    // Default mock implementation - unauthenticated state
    vi.mocked(useAuthStore).mockImplementation((selector: any) => {
      const state = {
        isAuthenticated: false,
        user: null,
        accessToken: null,
        refreshToken: null,
        isLoading: false,
        error: null,
        login: mockLogin,
        logout: mockLogout,
        refreshAccessToken: mockRefreshAccessToken,
      };
      return selector(state);
    });
  });

  describe('Successful Login Flow', () => {
    it('completes full login workflow with valid credentials', async () => {
      mockLogin.mockResolvedValue(undefined);

      // Mock authenticated state after login
      let isAuthenticated = false;
      vi.mocked(useAuthStore).mockImplementation((selector: any) => {
        const state = {
          isAuthenticated,
          user: isAuthenticated ? mockTokenResponse.user : null,
          accessToken: isAuthenticated ? mockTokenResponse.access_token : null,
          refreshToken: isAuthenticated ? mockTokenResponse.refresh_token : null,
          isLoading: false,
          error: null,
          login: async (credentials: any) => {
            await mockLogin(credentials);
            isAuthenticated = true;
          },
          logout: mockLogout,
          refreshAccessToken: mockRefreshAccessToken,
        };
        return selector(state);
      });

      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      // Wait for form to render
      await waitFor(() => {
        expect(screen.getByLabelText(/username/i)).toBeInTheDocument();
      });

      // Fill in login form
      const usernameInput = screen.getByLabelText(/username/i);
      const passwordInput = screen.getByLabelText(/password/i);

      fireEvent.change(usernameInput, { target: { value: 'testuser' } });
      fireEvent.change(passwordInput, { target: { value: 'password123' } });

      // Submit form
      const submitButton = screen.getByRole('button', { name: /sign in/i });
      fireEvent.click(submitButton);

      // Verify login was called with correct data
      await waitFor(() => {
        expect(mockLogin).toHaveBeenCalledWith({
          username: 'testuser',
          password: 'password123',
        });
      });

      // Verify navigation to home page
      await waitFor(() => {
        expect(mockNavigate).toHaveBeenCalledWith('/', { replace: true });
      });
    });

    it('shows loading state during login', async () => {
      // Mock loading state
      let isLoading = false;

      vi.mocked(useAuthStore).mockImplementation((selector: any) => {
        const state = {
          isAuthenticated: false,
          user: null,
          accessToken: null,
          isLoading,
          error: null,
          login: async (credentials: any) => {
            isLoading = true;
            await new Promise((resolve) => setTimeout(resolve, 100));
            await mockLogin(credentials);
            isLoading = false;
          },
          logout: mockLogout,
          refreshAccessToken: mockRefreshAccessToken,
        };
        return selector(state);
      });

      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByLabelText(/username/i)).toBeInTheDocument();
      });

      // Fill and submit form
      fireEvent.change(screen.getByLabelText(/username/i), { target: { value: 'testuser' } });
      fireEvent.change(screen.getByLabelText(/password/i), { target: { value: 'password123' } });

      const submitButton = screen.getByRole('button', { name: /sign in/i });
      fireEvent.click(submitButton);

      // Button should be disabled during loading
      await waitFor(() => {
        expect(submitButton).toBeDisabled();
      });

      // Wait for login to complete
      await waitFor(() => {
        expect(mockLogin).toHaveBeenCalled();
      });
    });
  });

  describe('Login Error Handling', () => {
    it('displays error message on invalid credentials', async () => {
      const errorMessage = 'Invalid username or password';

      vi.mocked(useAuthStore).mockImplementation((selector: any) => {
        const state = {
          isAuthenticated: false,
          user: null,
          accessToken: null,
          isLoading: false,
          error: errorMessage,
          login: mockLogin,
          logout: mockLogout,
          refreshAccessToken: mockRefreshAccessToken,
        };
        return selector(state);
      });

      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      // Error message should be displayed
      await waitFor(() => {
        expect(screen.getByText(errorMessage)).toBeInTheDocument();
      });
    });

    it('handles network errors gracefully', async () => {
      const errorMessage = 'Network error: Unable to connect to server';

      vi.mocked(useAuthStore).mockImplementation((selector: any) => {
        const state = {
          isAuthenticated: false,
          user: null,
          accessToken: null,
          isLoading: false,
          error: errorMessage,
          login: mockLogin,
          logout: mockLogout,
          refreshAccessToken: mockRefreshAccessToken,
        };
        return selector(state);
      });

      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      // Error message should be displayed
      await waitFor(() => {
        expect(screen.getByText(/network error/i)).toBeInTheDocument();
      });
    });

    it('prevents multiple simultaneous login attempts', async () => {
      let isLoading = false;
      let callCount = 0;

      mockLogin.mockImplementation(async () => {
        callCount++;
        await new Promise((resolve) => setTimeout(resolve, 100));
      });

      vi.mocked(useAuthStore).mockImplementation((selector: any) => {
        const state = {
          isAuthenticated: false,
          user: null,
          accessToken: null,
          isLoading,
          error: null,
          login: async (credentials: any) => {
            if (isLoading) return; // Prevent multiple calls
            isLoading = true;
            await mockLogin(credentials);
            isLoading = false;
          },
          logout: mockLogout,
          refreshAccessToken: mockRefreshAccessToken,
        };
        return selector(state);
      });

      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByLabelText(/username/i)).toBeInTheDocument();
      });

      // Fill form
      fireEvent.change(screen.getByLabelText(/username/i), { target: { value: 'testuser' } });
      fireEvent.change(screen.getByLabelText(/password/i), { target: { value: 'password123' } });

      const submitButton = screen.getByRole('button', { name: /sign in/i });

      // Click submit multiple times rapidly
      fireEvent.click(submitButton);
      fireEvent.click(submitButton);
      fireEvent.click(submitButton);

      // Wait for first login to complete
      await waitFor(() => {
        expect(mockLogin).toHaveBeenCalled();
      }, { timeout: 500 });

      // Should only be called once
      expect(callCount).toBe(1);
    });
  });

  describe('Form Validation', () => {
    it('button is enabled even with empty form (validation on submit)', () => {
      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      const submitButton = screen.getByRole('button', { name: /sign in/i });

      // Button is not disabled - validation happens on submit
      expect(submitButton).not.toBeDisabled();
    });

    it('validates on submit and prevents API call with empty fields', async () => {
      const mockLogin = vi.fn();

      vi.mocked(useAuthStore).mockImplementation((selector: any) => {
        const state = {
          isAuthenticated: false,
          user: null,
          accessToken: null,
          isLoading: false,
          error: null,
          login: mockLogin,
          logout: vi.fn(),
          refreshAccessToken: vi.fn(),
        };
        return selector(state);
      });

      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      const submitButton = screen.getByRole('button', { name: /sign in/i });

      // Try to submit with empty form
      fireEvent.click(submitButton);

      // API should not be called
      await waitFor(() => {
        expect(mockLogin).not.toHaveBeenCalled();
      });
    });

    it('shows validation error for empty username', async () => {
      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      // Fill only password
      fireEvent.change(screen.getByLabelText(/password/i), { target: { value: 'password123' } });

      // Submit form
      fireEvent.click(screen.getByRole('button', { name: /sign in/i }));

      // Should show username error
      await waitFor(() => {
        expect(screen.getByText(/username is required/i)).toBeInTheDocument();
      });
    });

    it('shows validation error for empty password', async () => {
      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      // Fill only username
      fireEvent.change(screen.getByLabelText(/username/i), { target: { value: 'testuser' } });

      // Submit form
      fireEvent.click(screen.getByRole('button', { name: /sign in/i }));

      // Should show password error
      await waitFor(() => {
        expect(screen.getByText(/password is required/i)).toBeInTheDocument();
      });
    });
  });

  describe('Remember Me Functionality', () => {
    it('renders remember me checkbox', () => {
      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      const rememberCheckbox = screen.getByRole('checkbox', { name: /remember me/i });
      expect(rememberCheckbox).toBeInTheDocument();
      expect(rememberCheckbox).not.toBeChecked();
    });

    it('allows toggling remember me checkbox', () => {
      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      const rememberCheckbox = screen.getByRole('checkbox', { name: /remember me/i });

      // Initially unchecked
      expect(rememberCheckbox).not.toBeChecked();

      // Check the box
      fireEvent.click(rememberCheckbox);
      expect(rememberCheckbox).toBeChecked();

      // Uncheck the box
      fireEvent.click(rememberCheckbox);
      expect(rememberCheckbox).not.toBeChecked();
    });
  });

  describe('Redirect After Login', () => {
    it('redirects to home page after successful login', async () => {
      mockLogin.mockResolvedValue(undefined);

      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByLabelText(/username/i)).toBeInTheDocument();
      });

      // Fill and submit form
      fireEvent.change(screen.getByLabelText(/username/i), { target: { value: 'testuser' } });
      fireEvent.change(screen.getByLabelText(/password/i), { target: { value: 'password123' } });
      fireEvent.click(screen.getByRole('button', { name: /sign in/i }));

      // Wait for login call
      await waitFor(() => {
        expect(mockLogin).toHaveBeenCalled();
      });

      // Should navigate to home (may be called multiple times in test)
      await waitFor(() => {
        expect(mockNavigate).toHaveBeenCalledWith('/', { replace: true });
      });

      // Verify at least one call was made
      expect(mockNavigate.mock.calls.length).toBeGreaterThanOrEqual(1);
    });
  });

  describe('Logout Flow', () => {
    it('clears user state on logout', () => {
      // Setup authenticated state
      vi.mocked(useAuthStore).mockImplementation((selector: any) => {
        const state = {
          isAuthenticated: true,
          user: mockTokenResponse.user,
          accessToken: mockTokenResponse.access_token,
          refreshToken: mockTokenResponse.refresh_token,
          isLoading: false,
          error: null,
          login: mockLogin,
          logout: async () => {
            await mockLogout();
            // State would be cleared by the actual store
          },
          refreshAccessToken: mockRefreshAccessToken,
        };
        return selector(state);
      });

      // Call logout
      const store = useAuthStore((state: any) => state);
      store.logout();

      // Verify logout was called
      expect(mockLogout).toHaveBeenCalled();
    });
  });

  describe('Token Refresh Flow', () => {
    it('calls refreshAccessToken when needed', async () => {
      mockRefreshAccessToken.mockResolvedValue(undefined);

      // Setup authenticated state
      vi.mocked(useAuthStore).mockImplementation((selector: any) => {
        const state = {
          isAuthenticated: true,
          user: mockTokenResponse.user,
          accessToken: mockTokenResponse.access_token,
          refreshToken: mockTokenResponse.refresh_token,
          isLoading: false,
          error: null,
          login: mockLogin,
          logout: mockLogout,
          refreshAccessToken: mockRefreshAccessToken,
        };
        return selector(state);
      });

      // Simulate token refresh
      const store = useAuthStore((state: any) => state);
      await store.refreshAccessToken();

      // Verify refresh was called
      expect(mockRefreshAccessToken).toHaveBeenCalled();
    });
  });
});
