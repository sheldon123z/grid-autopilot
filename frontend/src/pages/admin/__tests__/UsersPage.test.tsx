/**
 * UsersPage Component Tests
 *
 * Tests for user management page including listing, creating, editing, and deleting users
 */

import React from 'react';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';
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
    activateUser: vi.fn(),
    deactivateUser: vi.fn(),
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

// Mock the DataTable component to simplify testing
vi.mock('../../../components/ui/DataTable', () => ({
  DataTable: ({ data, columns, onRowClick, loading }: any) => {
    if (loading) {
      return <div role="status">Loading...</div>;
    }
    return (
      <div data-testid="data-table">
        <table>
          <thead>
            <tr>
              {columns.map((col: any) => (
                <th key={col.id}>{col.header}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.map((row: any, idx: number) => (
              <tr key={idx} onClick={() => onRowClick?.(row)}>
                {columns.map((col: any) => {
                  // Get value using accessor (can be string or function)
                  const value = typeof col.accessor === 'function'
                    ? col.accessor(row)
                    : row[col.accessor];

                  return (
                    <td key={col.id} data-testid={`cell-${col.id}`}>
                      {typeof col.cell === 'function'
                        ? col.cell(value, row)
                        : value}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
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
    },
    {
      id: 'user-2',
      username: 'user2',
      email: 'user2@example.com',
      full_name: 'User Two',
      phone: null,
      avatar_url: null,
      organization_id: 1,
      is_active: false,
      is_locked: false,
      failed_login_attempts: 0,
      last_login_at: null,
      settings: {},
      created_at: '2024-01-01T00:00:00Z',
      updated_at: '2024-01-01T00:00:00Z',
      roles: [],
      permissions: [],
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
    {
      id: 2,
      name: 'User',
      slug: 'user',
      description: 'Regular user role',
      organization_id: 1,
      is_system: false,
      is_default: true,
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
      total: 2,
      page: 1,
      size: 20,
      total_pages: 1,
    });

    vi.mocked(roleApi.getRoles).mockResolvedValue({
      items: mockRoles,
      total: 2,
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
    it('should render page header', async () => {
      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      expect(screen.getByText('User Management')).toBeInTheDocument();
      expect(screen.getByText(/manage user accounts/i)).toBeInTheDocument();
    });

    it('should render users table', async () => {
      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByTestId('data-table')).toBeInTheDocument();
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
        expect(screen.getByPlaceholderText(/search by username or email/i)).toBeInTheDocument();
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

    it('should display fetched users in table', async () => {
      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        const table = screen.getByTestId('data-table');
        expect(within(table).getByText('user1')).toBeInTheDocument();
        expect(within(table).getByText('user1@example.com')).toBeInTheDocument();
        expect(within(table).getByText('user2')).toBeInTheDocument();
        expect(within(table).getByText('user2@example.com')).toBeInTheDocument();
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
        total: 2,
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
        expect(screen.getByTestId('data-table')).toBeInTheDocument();
      });

      const searchInput = screen.getByPlaceholderText(/search by username or email/i);
      fireEvent.change(searchInput, { target: { value: 'user2' } });

      await waitFor(() => {
        expect(userApi.getUsers).toHaveBeenCalledWith({
          page: 1,
          size: 20,
          search: 'user2',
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
        expect(screen.getByTestId('data-table')).toBeInTheDocument();
      });

      const createButton = screen.getByRole('button', { name: /create user/i });
      fireEvent.click(createButton);

      await waitFor(() => {
        const dialog = screen.getByRole('dialog');
        expect(dialog).toBeInTheDocument();
        // Verify modal title within dialog to avoid matching button text
        expect(within(dialog).getByText(/create user/i)).toBeInTheDocument();
      });
    });

    it('should validate required fields', async () => {
      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByTestId('data-table')).toBeInTheDocument();
      });

      const createButton = screen.getByRole('button', { name: /create user/i });
      fireEvent.click(createButton);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      const submitButton = screen.getByRole('button', { name: /^create$/i });
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(screen.getByText(/username is required/i)).toBeInTheDocument();
      });
    });

    it('should create user with valid data', async () => {
      const newUser: User = {
        ...mockUsers[0],
        id: 'user-3',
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
        expect(screen.getByTestId('data-table')).toBeInTheDocument();
      });

      const createButton = screen.getByRole('button', { name: /create user/i });
      fireEvent.click(createButton);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      // Use placeholders to target form fields
      const usernameInput = await waitFor(() => screen.getByPlaceholderText('johndoe'));
      const emailInput = screen.getByPlaceholderText('john@example.com');
      const passwordInput = screen.getByPlaceholderText('Min 8 characters');

      fireEvent.change(usernameInput, { target: { value: 'newuser' } });
      fireEvent.change(emailInput, { target: { value: 'newuser@example.com' } });
      fireEvent.change(passwordInput, { target: { value: 'Password123!' } });

      // Fill required organization field
      const orgSelect = screen.getByLabelText(/organization/i);
      fireEvent.change(orgSelect, { target: { value: '1' } });

      // Fill required roles field (MultiSelect component) - use combobox role
      const rolesCombobox = screen.getByRole('combobox', { name: /roles/i });
      fireEvent.click(rolesCombobox);

      // Wait for dropdown to open and select an option
      await waitFor(() => {
        const options = screen.getAllByRole('option');
        expect(options.length).toBeGreaterThan(0);
      });

      const firstOption = screen.getAllByRole('option')[0];
      fireEvent.click(firstOption);

      const submitButton = screen.getByRole('button', { name: /^create$/i });
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(userApi.createUser).toHaveBeenCalled();
      });
    });

    it('should close modal after successful creation', async () => {
      const newUser: User = {
        ...mockUsers[0],
        id: 'user-3',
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
        expect(screen.getByTestId('data-table')).toBeInTheDocument();
      });

      const createButton = screen.getByRole('button', { name: /create user/i });
      fireEvent.click(createButton);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      // Use placeholders to target form fields
      const usernameInput = screen.getByPlaceholderText('johndoe');
      const emailInput = screen.getByPlaceholderText('john@example.com');
      const passwordInput = screen.getByPlaceholderText('Min 8 characters');

      fireEvent.change(usernameInput, { target: { value: 'newuser' } });
      fireEvent.change(emailInput, { target: { value: 'newuser@example.com' } });
      fireEvent.change(passwordInput, { target: { value: 'Password123!' } });

      // Fill required organization field
      const orgSelect = screen.getByLabelText(/organization/i);
      fireEvent.change(orgSelect, { target: { value: '1' } });

      // Fill required roles field (MultiSelect component) - use combobox role
      const rolesCombobox = screen.getByRole('combobox', { name: /roles/i });
      fireEvent.click(rolesCombobox);

      // Wait for dropdown to open and select an option
      await waitFor(() => {
        const options = screen.getAllByRole('option');
        expect(options.length).toBeGreaterThan(0);
      });

      const firstOption = screen.getAllByRole('option')[0];
      fireEvent.click(firstOption);

      const submitButton = screen.getByRole('button', { name: /^create$/i });
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
      });
    });
  });

  describe('Edit User', () => {
    it('should open edit modal when clicking edit button', async () => {
      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        const table = screen.getByTestId('data-table');
        expect(within(table).getByText('user1')).toBeInTheDocument();
      });

      // Find the edit button in the table row
      const editButtons = screen.getAllByTestId('edit-button');
      fireEvent.click(editButtons[0]);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
        expect(screen.getByText(/edit user/i)).toBeInTheDocument();
      });
    });

    it('should update user with valid data', async () => {
      const updatedUser: User = {
        ...mockUsers[0],
        full_name: 'Updated User',
      };

      vi.mocked(userApi.updateUser).mockResolvedValue(updatedUser);

      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        const table = screen.getByTestId('data-table');
        expect(within(table).getByText('user1')).toBeInTheDocument();
      });

      const editButtons = screen.getAllByTestId('edit-button');
      fireEvent.click(editButtons[0]);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      // Use placeholder to target full name field
      const fullNameInput = screen.getByPlaceholderText('John Doe');
      fireEvent.change(fullNameInput, { target: { value: 'Updated User' } });

      // Button text is "Update" not "Save" in edit modal
      const submitButton = screen.getByRole('button', { name: /^update$/i });
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(userApi.updateUser).toHaveBeenCalled();
      });
    });
  });

  describe('Delete User', () => {
    it('should open delete confirmation modal', async () => {
      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        const table = screen.getByTestId('data-table');
        expect(within(table).getByText('user1')).toBeInTheDocument();
      });

      const deleteButtons = screen.getAllByTestId('delete-button');
      fireEvent.click(deleteButtons[0]);

      await waitFor(() => {
        const dialog = screen.getByRole('dialog');
        expect(dialog).toBeInTheDocument();
        // Multiple "Delete User" texts exist (title + content), just verify dialog opened
        expect(within(dialog).getAllByText(/delete user/i).length).toBeGreaterThan(0);
      });
    });

    it('should delete user on confirmation', async () => {
      vi.mocked(userApi.deleteUser).mockResolvedValue({
        message: 'User deleted successfully',
      });

      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      // Wait for table and buttons to load
      await waitFor(() => {
        const table = screen.getByTestId('data-table');
        expect(within(table).getByText('user1')).toBeInTheDocument();
        expect(within(table).getByText('user2')).toBeInTheDocument();
      });

      // Wait for delete buttons to be available and click the second one (user-2)
      const deleteButtons = await waitFor(() => {
        const buttons = screen.getAllByTestId('delete-button');
        expect(buttons.length).toBe(2);
        return buttons;
      });

      fireEvent.click(deleteButtons[1]); // Delete user-2 instead

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      const confirmButton = screen.getByRole('button', { name: /delete/i });
      fireEvent.click(confirmButton);

      await waitFor(() => {
        expect(userApi.deleteUser).toHaveBeenCalledWith('user-2');
      });
    });
  });

  describe('User Activation', () => {
    it('should activate inactive user', async () => {
      // Mock the activateUser API call
      vi.mocked(userApi.activateUser).mockResolvedValue({
        message: 'User activated successfully',
      });

      // Mock getUsers to return updated list after activation
      vi.mocked(userApi.getUsers).mockResolvedValueOnce({
        items: mockUsers,
        total: 2,
        page: 1,
        size: 20,
        total_pages: 1,
      }).mockResolvedValueOnce({
        items: mockUsers.map(u => u.id === 'user-2' ? { ...u, is_active: true } : u),
        total: 2,
        page: 1,
        size: 20,
        total_pages: 1,
      });

      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      // Wait for the table to load and activate button to appear
      await waitFor(() => {
        expect(screen.getByTestId('data-table')).toBeInTheDocument();
      });

      const activateButton = await waitFor(() => {
        const buttons = screen.queryAllByTestId('activate-button');
        expect(buttons.length).toBeGreaterThan(0);
        return buttons[0];
      });

      fireEvent.click(activateButton);

      // Wait for the API call to complete
      await waitFor(() => {
        expect(userApi.activateUser).toHaveBeenCalledWith('user-2');
      }, { timeout: 3000 });
    });

    it('should deactivate active user', async () => {
      // Mock the deactivateUser API call
      vi.mocked(userApi.deactivateUser).mockResolvedValue({
        message: 'User deactivated successfully',
      });

      // Mock getUsers to return updated list after deactivation
      vi.mocked(userApi.getUsers).mockResolvedValueOnce({
        items: mockUsers,
        total: 2,
        page: 1,
        size: 20,
        total_pages: 1,
      }).mockResolvedValueOnce({
        items: mockUsers.map(u => u.id === 'user-1' ? { ...u, is_active: false } : u),
        total: 2,
        page: 1,
        size: 20,
        total_pages: 1,
      });

      render(
        <BrowserRouter>
          <UsersPage />
        </BrowserRouter>
      );

      // Wait for the table to load and deactivate button to appear
      await waitFor(() => {
        expect(screen.getByTestId('data-table')).toBeInTheDocument();
      });

      const deactivateButton = await waitFor(() => {
        const buttons = screen.queryAllByTestId('deactivate-button');
        expect(buttons.length).toBeGreaterThan(0);
        return buttons[0];
      });

      fireEvent.click(deactivateButton);

      // Wait for the API call to complete
      await waitFor(() => {
        expect(userApi.deactivateUser).toHaveBeenCalledWith('user-1');
      }, { timeout: 3000 });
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
        expect(screen.getByTestId('data-table')).toBeInTheDocument();
      });

      expect(screen.queryByRole('button', { name: /create user/i })).not.toBeInTheDocument();
    });

    it('should hide edit/delete buttons for users without write permission', async () => {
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
        expect(screen.getByTestId('data-table')).toBeInTheDocument();
      });

      expect(screen.queryAllByTestId('edit-button')).toHaveLength(0);
      expect(screen.queryAllByTestId('delete-button')).toHaveLength(0);
    });
  });
});
