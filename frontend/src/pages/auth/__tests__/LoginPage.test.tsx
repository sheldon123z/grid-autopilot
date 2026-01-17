/**
 * LoginPage Component Tests
 *
 * Tests for login page rendering, form validation, and authentication flow
 */

import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { BrowserRouter, MemoryRouter } from 'react-router-dom';
import { LoginPage } from '../LoginPage';
import { useAuthStore } from '../../../stores/authStore';
import type { TokenResponse } from '../../../types/auth';

// Mock the auth store
vi.mock('../../../stores/authStore', () => ({
  useAuthStore: vi.fn(),
}));

// Mock useNavigate
const mockNavigate = vi.fn();
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom');
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  };
});

describe('LoginPage', () => {
  const mockLogin = vi.fn();
  const mockTokenResponse: TokenResponse = {
    access_token: 'test-token',
    refresh_token: 'test-refresh',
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
      roles: ['user'],
      permissions: [],
      current_organization: {
        id: 1,
        name: 'Test Org',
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
    mockNavigate.mockClear();

    // Default mock implementation
    vi.mocked(useAuthStore).mockImplementation((selector: any) => {
      const state = {
        login: mockLogin,
        error: null,
        isLoading: false,
      };
      return selector(state);
    });
  });

  describe('Rendering', () => {
    it('should render login form', () => {
      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      expect(screen.getByText('Grid AutoPilot')).toBeInTheDocument();
      expect(screen.getByText('Sign in to your account')).toBeInTheDocument();
      expect(screen.getByLabelText(/username/i)).toBeInTheDocument();
      expect(screen.getByLabelText(/password/i)).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /sign in/i })).toBeInTheDocument();
    });

    it('should render remember me checkbox', () => {
      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      expect(screen.getByLabelText(/remember me/i)).toBeInTheDocument();
    });

    it('should render forgot password link', () => {
      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      const forgotPasswordLink = screen.getByText(/forgot your password/i);
      expect(forgotPasswordLink).toBeInTheDocument();
      expect(forgotPasswordLink.closest('a')).toHaveAttribute('href', '/forgot-password');
    });

    it('should render copyright text', () => {
      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      const year = new Date().getFullYear();
      expect(screen.getByText(new RegExp(`© ${year} Grid AutoPilot`))).toBeInTheDocument();
    });
  });

  describe('Form Validation', () => {
    it('should show error when username is empty', async () => {
      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      const submitButton = screen.getByRole('button', { name: /sign in/i });
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(screen.getByText('Username is required')).toBeInTheDocument();
      });

      expect(mockLogin).not.toHaveBeenCalled();
    });

    it('should show error when password is empty', async () => {
      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      const usernameInput = screen.getByLabelText(/username/i);
      fireEvent.change(usernameInput, { target: { value: 'testuser' } });

      const submitButton = screen.getByRole('button', { name: /sign in/i });
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(screen.getByText('Password is required')).toBeInTheDocument();
      });

      expect(mockLogin).not.toHaveBeenCalled();
    });

    it('should show errors for both fields when empty', async () => {
      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      const submitButton = screen.getByRole('button', { name: /sign in/i });
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(screen.getByText('Username is required')).toBeInTheDocument();
        expect(screen.getByText('Password is required')).toBeInTheDocument();
      });
    });

    it('should not show errors when form is valid', async () => {
      mockLogin.mockResolvedValue(mockTokenResponse);

      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      const usernameInput = screen.getByLabelText(/username/i);
      const passwordInput = screen.getByLabelText(/password/i);

      fireEvent.change(usernameInput, { target: { value: 'testuser' } });
      fireEvent.change(passwordInput, { target: { value: 'password123' } });

      const submitButton = screen.getByRole('button', { name: /sign in/i });
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(mockLogin).toHaveBeenCalled();
      });

      expect(screen.queryByText('Username is required')).not.toBeInTheDocument();
      expect(screen.queryByText('Password is required')).not.toBeInTheDocument();
    });
  });

  describe('Login Success Flow', () => {
    it('should call login with correct credentials', async () => {
      mockLogin.mockResolvedValue(mockTokenResponse);

      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      const usernameInput = screen.getByLabelText(/username/i);
      const passwordInput = screen.getByLabelText(/password/i);

      fireEvent.change(usernameInput, { target: { value: 'testuser' } });
      fireEvent.change(passwordInput, { target: { value: 'password123' } });

      const submitButton = screen.getByRole('button', { name: /sign in/i });
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(mockLogin).toHaveBeenCalledWith({
          username: 'testuser',
          password: 'password123',
          organization_slug: undefined,
        });
      });
    });

    it('should navigate to home page after successful login', async () => {
      mockLogin.mockResolvedValue(mockTokenResponse);

      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      const usernameInput = screen.getByLabelText(/username/i);
      const passwordInput = screen.getByLabelText(/password/i);

      fireEvent.change(usernameInput, { target: { value: 'testuser' } });
      fireEvent.change(passwordInput, { target: { value: 'password123' } });

      const submitButton = screen.getByRole('button', { name: /sign in/i });
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(mockNavigate).toHaveBeenCalledWith('/', { replace: true });
      });
    });

    it('should navigate to intended page after successful login', async () => {
      mockLogin.mockResolvedValue(mockTokenResponse);

      const fromLocation = { pathname: '/admin/users' };

      render(
        <MemoryRouter initialEntries={[{ pathname: '/login', state: { from: fromLocation } }]}>
          <LoginPage />
        </MemoryRouter>
      );

      const usernameInput = screen.getByLabelText(/username/i);
      const passwordInput = screen.getByLabelText(/password/i);

      fireEvent.change(usernameInput, { target: { value: 'testuser' } });
      fireEvent.change(passwordInput, { target: { value: 'password123' } });

      const submitButton = screen.getByRole('button', { name: /sign in/i });
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(mockNavigate).toHaveBeenCalledWith('/admin/users', { replace: true });
      });
    });
  });

  describe('Login Failure Handling', () => {
    it('should display error message from store on login failure', async () => {
      const errorMessage = 'Invalid credentials';
      mockLogin.mockRejectedValue(new Error(errorMessage));

      vi.mocked(useAuthStore).mockImplementation((selector: any) => {
        const state = {
          login: mockLogin,
          error: errorMessage,
          isLoading: false,
        };
        return selector(state);
      });

      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      expect(screen.getByText('Login Failed')).toBeInTheDocument();
      expect(screen.getByText(errorMessage)).toBeInTheDocument();
    });

    it('should not navigate on login failure', async () => {
      mockLogin.mockRejectedValue(new Error('Login failed'));

      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      const usernameInput = screen.getByLabelText(/username/i);
      const passwordInput = screen.getByLabelText(/password/i);

      fireEvent.change(usernameInput, { target: { value: 'testuser' } });
      fireEvent.change(passwordInput, { target: { value: 'wrongpassword' } });

      const submitButton = screen.getByRole('button', { name: /sign in/i });
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(mockLogin).toHaveBeenCalled();
      });

      expect(mockNavigate).not.toHaveBeenCalled();
    });
  });

  describe('Loading State', () => {
    it('should show loading state during login', () => {
      vi.mocked(useAuthStore).mockImplementation((selector: any) => {
        const state = {
          login: mockLogin,
          error: null,
          isLoading: true,
        };
        return selector(state);
      });

      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      expect(screen.getByText(/signing in/i)).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /signing in/i })).toBeDisabled();
    });

    it('should disable form inputs during login', () => {
      vi.mocked(useAuthStore).mockImplementation((selector: any) => {
        const state = {
          login: mockLogin,
          error: null,
          isLoading: true,
        };
        return selector(state);
      });

      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      const usernameInput = screen.getByLabelText(/username/i);
      const passwordInput = screen.getByLabelText(/password/i);
      const rememberMeCheckbox = screen.getByLabelText(/remember me/i);

      expect(usernameInput).toBeDisabled();
      expect(passwordInput).toBeDisabled();
      expect(rememberMeCheckbox).toBeDisabled();
    });
  });

  describe('Form Interaction', () => {
    it('should update username field on change', () => {
      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      const usernameInput = screen.getByLabelText(/username/i) as HTMLInputElement;
      fireEvent.change(usernameInput, { target: { value: 'newuser' } });

      expect(usernameInput.value).toBe('newuser');
    });

    it('should update password field on change', () => {
      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      const passwordInput = screen.getByLabelText(/password/i) as HTMLInputElement;
      fireEvent.change(passwordInput, { target: { value: 'newpassword' } });

      expect(passwordInput.value).toBe('newpassword');
    });

    it('should toggle remember me checkbox', () => {
      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      const rememberMeCheckbox = screen.getByLabelText(/remember me/i) as HTMLInputElement;
      expect(rememberMeCheckbox.checked).toBe(false);

      fireEvent.click(rememberMeCheckbox);
      expect(rememberMeCheckbox.checked).toBe(true);

      fireEvent.click(rememberMeCheckbox);
      expect(rememberMeCheckbox.checked).toBe(false);
    });

    it('should submit form on Enter key in password field', async () => {
      mockLogin.mockResolvedValue(mockTokenResponse);

      render(
        <BrowserRouter>
          <LoginPage />
        </BrowserRouter>
      );

      const usernameInput = screen.getByLabelText(/username/i);
      const passwordInput = screen.getByLabelText(/password/i);

      fireEvent.change(usernameInput, { target: { value: 'testuser' } });
      fireEvent.change(passwordInput, { target: { value: 'password123' } });
      fireEvent.submit(passwordInput.closest('form')!);

      await waitFor(() => {
        expect(mockLogin).toHaveBeenCalled();
      });
    });
  });
});
