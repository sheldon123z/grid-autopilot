/**
 * UsersPage Component Tests
 *
 * Tests for user management page including listing, creating, editing, and deleting users
 */

import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { UsersPage } from '../UsersPage';
import { useAuthStore } from '../../../stores/authStore';
import { userApi } from '../../../api/userApi';
import { roleApi } from '../../../api/roleApi';
import { orgApi } from '../../../api/orgApi';
import type { User, Role, Organization } from '../../../types/auth';

// Mock the auth store
vi.mock('../../../stores/authStore', () => ({
  useAuthStore: vi.fn(),
}));

// Mock the APIs
vi.mock('../../../api/userApi', () => ({
  userApi: {
    getUsers: vi.fn(),
    createUser: vi.fn(),
    updateUser: vi.fn(),
    deleteUser: vi.fn(),
  },
}));

vi.mock('../../../api/roleApi', () => ({
  roleApi: {
    getRoles: vi.fn(),
  },
}));

vi.mock('../../../api/orgApi', () => ({
  orgApi: {
    getOrganizations: vi.fn(),
  },
}));

describe('UsersPage', () => {
  const mockUsers: User[] = [
    {
      id: 'user-1',
      username: 'user1',
      email: 'user1@example.com',
      full_name: 'User One',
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
      roles: [{
        id: 1,
        name: 'Admin',
        slug: 'admin',
        description: 'Administrator role',
        organization_id: 1,
        is_system: true,
        is_default: false,
        permissions: [],
        created_at: '2024-01-01T00:00:00Z',
        updated_at: '2024-01-01T00:00:00Z',
      }],
      permissions: ['users:read', 'users:write'],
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
  ];

  const mockRoles: Role[] = [
    {
      id: 1,
      name: 'Admin',
      slug: 'admin',
      description: 'Administrator role',
      organization_id: 1,
      is_system: true,
      is_default: false,
      created_at: '2024-01-01T00:00:00Z',
      updated_at: '2024-01-01T00:00:00Z',
      permissions: [],
    },
  ];

  const mockOrganizations: Organization[] = [
    {
      id: 1,
      name: 'Test Org',
      slug: 'test-org',
      description: 'Test organization',
      logo_url: null,
      settings: {},
      is_active: true,
      created_at: '2024-01-01T00:00:00Z',
      updated_at: '2024-01-01T00:00:00Z',
    },
  ];

  beforeEach(() => {
    vi.clearAllMocks();

    // Mock auth store - zustand selector pattern
    vi.mocked(useAuthStore).mockImplementation((selector: any) => {
      if (typeof selector === 'function') {
        const state = {
          hasPermission: () => true,
          user: mockUsers[0],
        };
        return selector(state);
      }
      // Return default state if no selector
      return {
        hasPermission: () => true,
        user: mockUsers[0],
      };
    });

    // Mock API responses
    vi.mocked(userApi.getUsers).mockResolvedValue({
      items: mockUsers,
      total: 1,
      page: 1,
      size: 20,
      total_pages: 1,
    });

    vi.mocked(roleApi.getRoles).mockResolvedValue({
      items: mockRoles,
      total: 1,
      page: 1,
      size: 100,
      total_pages: 1,
    });

    vi.mocked(orgApi.getOrganizations).mockResolvedValue({
      items: mockOrganizations,
      total: 1,
      page: 1,
      size: 100,
      total_pages: 1,
    });
  });

  describe('Rendering', () => {
    it('should render users table with data', async () => {
      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('user1')).toBeInTheDocument();
        expect(screen.getByText('user1@example.com')).toBeInTheDocument();
      });
    });

    it('should render create user button for users with write permission', async () => {
      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByRole('button', { name: /create user/i })).toBeInTheDocument();
      });
    });

    it('should render search input', async () => {
      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByPlaceholderText(/search users/i)).toBeInTheDocument();
      });
    });
  });

  describe('User Listing', () => {
    it('should fetch users on mount', async () => {
      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(userApi.getUsers).toHaveBeenCalledWith({
          page: 1,
          size: 20,
          search: undefined,
        });
      });
    });

    it('should handle loading state', async () => {
      // Delay the API response
      let resolveUsers: any;
      const usersPromise = new Promise((resolve) => {
        resolveUsers = resolve;
      });
      vi.mocked(userApi.getUsers).mockReturnValue(usersPromise as any);

      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      // Should show loading state initially
      expect(screen.getByRole('status')).toBeInTheDocument();

      // Resolve the promise
      resolveUsers({
        items: mockUsers,
        total: 1,
        page: 1,
        size: 20,
        total_pages: 1,
      });

      await waitFor(() => {
        expect(screen.queryByRole('status')).not.toBeInTheDocument();
      });
    });

    it('should filter users by search query', async () => {
      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('user1')).toBeInTheDocument();
      });

      const searchInput = screen.getByPlaceholderText(/search users/i);
      fireEvent.change(searchInput, { target: { value: 'test' } });

      await waitFor(() => {
        expect(userApi.getUsers).toHaveBeenCalledWith({
          page: 1,
          size: 20,
          search: 'test',
        });
      });
    });
  });

  describe('Create User', () => {
    it('should open create modal when clicking create button', async () => {
      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('user1')).toBeInTheDocument();
      });

      const createButton = screen.getByRole('button', { name: /create user/i });
      fireEvent.click(createButton);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
        expect(screen.getByText(/create new user/i)).toBeInTheDocument();
      });
    });

    it('should validate required fields', async () => {
      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('user1')).toBeInTheDocument();
      });

      const createButton = screen.getByRole('button', { name: /create user/i });
      fireEvent.click(createButton);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      const submitButton = screen.getByRole('button', { name: /create/i });
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(screen.getByText(/username is required/i)).toBeInTheDocument();
      });
    });

    it('should create user with valid data', async () => {
      const newUser: User = {
        ...mockUsers[0],
        id: 'user-2',
        username: 'newuser',
        email: 'newuser@example.com',
        full_name: 'New User',
      };

      vi.mocked(userApi.createUser).mockResolvedValue(newUser);

      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('user1')).toBeInTheDocument();
      });

      const createButton = screen.getByRole('button', { name: /create user/i });
      fireEvent.click(createButton);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      // Fill in the form
      const usernameInput = screen.getByLabelText(/username/i);
      const emailInput = screen.getByLabelText(/email/i);
      const passwordInput = screen.getByLabelText(/^password$/i);

      fireEvent.change(usernameInput, { target: { value: 'newuser' } });
      fireEvent.change(emailInput, { target: { value: 'newuser@example.com' } });
      fireEvent.change(passwordInput, { target: { value: 'Password123!' } });

      const submitButton = screen.getByRole('button', { name: /create/i });
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(userApi.createUser).toHaveBeenCalled();
      });
    });
  });

  describe('Permission Checking', () => {
    it('should hide create button for users without write permission', async () => {
      vi.mocked(useAuthStore).mockImplementation((selector: any) => {
        if (typeof selector === 'function') {
          const state = {
            hasPermission: (perm: string) => perm === 'users:read',
            user: mockUsers[0],
          };
          return selector(state);
        }
        return {
          hasPermission: (perm: string) => perm === 'users:read',
          user: mockUsers[0],
        };
      });

      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('user1')).toBeInTheDocument();
      });

      expect(screen.queryByRole('button', { name: /create user/i })).not.toBeInTheDocument();
    });
  });
});
