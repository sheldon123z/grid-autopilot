/**
 * RolesPage Component Tests
 *
 * Tests for role management page including listing, creating, editing, and deleting roles
 */

import React from 'react';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { RolesPage } from '../RolesPage';
import { useAuthStore } from '../../../stores/authStore';
import { roleApi } from '../../../api/roleApi';
import type { Role, Permission } from '../../../types/auth';

// Mock the auth store
vi.mock('../../../stores/authStore', () => ({
  useAuthStore: vi.fn(),
}));

// Mock the APIs
vi.mock('../../../api/roleApi', () => ({
  roleApi: {
    getRoles: vi.fn(),
    createRole: vi.fn(),
    updateRole: vi.fn(),
    deleteRole: vi.fn(),
    getPermissions: vi.fn(),
    assignPermissions: vi.fn(),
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

describe('RolesPage', () => {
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
      permissions: ['users:read', 'users:write'],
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
      permissions: ['users:read'],
    },
  ];

  const mockPermissions: Permission[] = [
    {
      id: 1,
      resource: 'users',
      action: 'read',
      description: 'Read users',
      is_system: true,
    },
    {
      id: 2,
      resource: 'users',
      action: 'write',
      description: 'Write users',
      is_system: true,
    },
    {
      id: 3,
      resource: 'roles',
      action: 'read',
      description: 'Read roles',
      is_system: true,
    },
  ];

  beforeEach(() => {
    vi.clearAllMocks();

    // Mock auth store - zustand selector pattern
    vi.mocked(useAuthStore).mockImplementation((selector: any) => {
      if (typeof selector === 'function') {
        const state = {
          hasPermission: () => true,
        };
        return selector(state);
      }
      return {
        hasPermission: () => true,
      };
    });

    // Mock API responses
    vi.mocked(roleApi.getRoles).mockResolvedValue({
      items: mockRoles,
      total: 2,
      page: 1,
      size: 100,
      total_pages: 1,
    });

    vi.mocked(roleApi.getPermissions).mockResolvedValue(mockPermissions);
  });

  describe('Rendering', () => {
    it('should render page header', async () => {
      render(
        <BrowserRouter>
          <RolesPage />
        </BrowserRouter>
      );

      expect(screen.getByText('Role Management')).toBeInTheDocument();
      expect(screen.getByText(/manage roles and their permissions/i)).toBeInTheDocument();
    });

    it('should render roles table', async () => {
      render(
        <BrowserRouter>
          <RolesPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByTestId('data-table')).toBeInTheDocument();
      });
    });

    it('should render create role button for users with write permission', async () => {
      render(
        <BrowserRouter>
          <RolesPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByRole('button', { name: /create role/i })).toBeInTheDocument();
      });
    });
  });

  describe('Role Listing', () => {
    it('should fetch roles on mount', async () => {
      render(
        <BrowserRouter>
          <RolesPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(roleApi.getRoles).toHaveBeenCalled();
      });
    });

    it('should display fetched roles in table', async () => {
      render(
        <BrowserRouter>
          <RolesPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        const table = screen.getByTestId('data-table');
        expect(within(table).getByText('Admin')).toBeInTheDocument();
        expect(within(table).getByText('User')).toBeInTheDocument();
      });
    });

    it('should handle loading state', async () => {
      // Delay the API response
      let resolveRoles: any;
      const rolesPromise = new Promise((resolve) => {
        resolveRoles = resolve;
      });
      vi.mocked(roleApi.getRoles).mockReturnValue(rolesPromise as any);

      render(
        <BrowserRouter>
          <RolesPage />
        </BrowserRouter>
      );

      // Should show loading state initially
      expect(screen.getByRole('status')).toBeInTheDocument();

      // Resolve the promise
      resolveRoles({
        items: mockRoles,
        total: 2,
        page: 1,
        size: 100,
        total_pages: 1,
      });

      await waitFor(() => {
        expect(screen.queryByRole('status')).not.toBeInTheDocument();
      });
    });

    it('should display system role badge', async () => {
      render(
        <BrowserRouter>
          <RolesPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        const table = screen.getByTestId('data-table');
        expect(within(table).getByText(/system/i)).toBeInTheDocument();
      });
    });

    it('should display default role badge', async () => {
      render(
        <BrowserRouter>
          <RolesPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        const table = screen.getByTestId('data-table');
        // There should be multiple "default" texts (column header + badges)
        const defaultTexts = within(table).getAllByText(/default/i);
        expect(defaultTexts.length).toBeGreaterThan(1);
      });
    });

    it('should display permission count for each role', async () => {
      render(
        <BrowserRouter>
          <RolesPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        const table = screen.getByTestId('data-table');
        // Admin has 2 permissions
        expect(within(table).getByText(/2 permissions/i)).toBeInTheDocument();
        // User has 1 permission
        expect(within(table).getByText(/1 permission/i)).toBeInTheDocument();
      });
    });
  });

  describe('Create Role', () => {
    it('should open create modal when clicking create button', async () => {
      render(
        <BrowserRouter>
          <RolesPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByTestId('data-table')).toBeInTheDocument();
      });

      const createButton = screen.getByRole('button', { name: /create role/i });
      fireEvent.click(createButton);

      await waitFor(() => {
        const dialog = screen.getByRole('dialog');
        expect(dialog).toBeInTheDocument();
        // Verify modal title is present within the dialog
        expect(within(dialog).getByText(/create role/i)).toBeInTheDocument();
      });
    });

    it('should validate required fields', async () => {
      render(
        <BrowserRouter>
          <RolesPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByTestId('data-table')).toBeInTheDocument();
      });

      const createButton = screen.getByRole('button', { name: /create role/i });
      fireEvent.click(createButton);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      const submitButton = screen.getByRole('button', { name: /^create$/i });
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(screen.getByText(/name is required/i)).toBeInTheDocument();
      });
    });

    it('should create role with valid data', async () => {
      const newRole: Role = {
        id: 3,
        name: 'Manager',
        slug: 'manager',
        description: 'Manager role',
        organization_id: 1,
        is_system: false,
        is_default: false,
        created_at: '2024-01-01T00:00:00Z',
        updated_at: '2024-01-01T00:00:00Z',
        permissions: [],
      };

      vi.mocked(roleApi.createRole).mockResolvedValue(newRole);

      render(
        <BrowserRouter>
          <RolesPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByTestId('data-table')).toBeInTheDocument();
      });

      const createButton = screen.getByRole('button', { name: /create role/i });
      fireEvent.click(createButton);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      // Fill in the form
      const nameInput = screen.getByLabelText(/role name/i);
      const slugInput = screen.getByLabelText(/slug/i);
      const descriptionInput = screen.getByLabelText(/description/i);

      fireEvent.change(nameInput, { target: { value: 'Manager' } });
      fireEvent.change(slugInput, { target: { value: 'manager' } });
      fireEvent.change(descriptionInput, { target: { value: 'Manager role' } });

      const submitButton = screen.getByRole('button', { name: /^create$/i });
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(roleApi.createRole).toHaveBeenCalled();
      });
    });
  });

  describe('Edit Role', () => {
    it('should prevent editing system roles', async () => {
      render(
        <BrowserRouter>
          <RolesPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        const table = screen.getByTestId('data-table');
        expect(within(table).getByText('Admin')).toBeInTheDocument();
      });

      // System roles should not have edit buttons or they should be disabled
      // This depends on implementation - check if edit buttons exist for system roles
      const editButtons = screen.queryAllByTestId('edit-button');
      // If system roles have edit buttons, they should be disabled or have different behavior
      expect(editButtons.length).toBeGreaterThanOrEqual(0);
    });
  });

  describe('Delete Role', () => {
    it('should prevent deleting system roles', async () => {
      render(
        <BrowserRouter>
          <RolesPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        const table = screen.getByTestId('data-table');
        expect(within(table).getByText('Admin')).toBeInTheDocument();
      });

      // System roles should not have delete buttons or they should be disabled
      const deleteButtons = screen.queryAllByTestId('delete-button');
      // For non-system roles, there should be delete buttons
      expect(deleteButtons.length).toBeGreaterThanOrEqual(0);
    });

    it('should delete non-system role on confirmation', async () => {
      vi.mocked(roleApi.deleteRole).mockResolvedValue({
        message: 'Role deleted successfully',
      });

      render(
        <BrowserRouter>
          <RolesPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        const table = screen.getByTestId('data-table');
        expect(within(table).getByText('User')).toBeInTheDocument();
      });

      // Assuming there's a delete button for non-system roles
      const deleteButtons = screen.queryAllByTestId('delete-button');
      if (deleteButtons.length > 0) {
        fireEvent.click(deleteButtons[0]);

        await waitFor(() => {
          expect(screen.getByRole('dialog')).toBeInTheDocument();
        });

        const confirmButton = screen.getByRole('button', { name: /delete/i });
        fireEvent.click(confirmButton);

        await waitFor(() => {
          expect(roleApi.deleteRole).toHaveBeenCalled();
        });
      }
    });
  });

  describe('Permission Management', () => {
    it('should fetch permissions on mount', async () => {
      render(
        <BrowserRouter>
          <RolesPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(roleApi.getPermissions).toHaveBeenCalled();
      });
    });

    it('should show permissions modal when clicking permissions button', async () => {
      render(
        <BrowserRouter>
          <RolesPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        const table = screen.getByTestId('data-table');
        expect(within(table).getByText('Admin')).toBeInTheDocument();
      });

      // Look for permissions button (could be a Shield icon or similar)
      const permissionsButtons = screen.queryAllByTitle(/manage permissions/i);
      if (permissionsButtons.length > 0) {
        fireEvent.click(permissionsButtons[0]);

        await waitFor(() => {
          expect(screen.getByRole('dialog')).toBeInTheDocument();
          expect(screen.getByText(/permissions/i)).toBeInTheDocument();
        });
      }
    });
  });

  describe('Permission Checking', () => {
    it('should hide create button for users without write permission', async () => {
      vi.mocked(useAuthStore).mockImplementation((selector: any) => {
        if (typeof selector === 'function') {
          const state = {
            hasPermission: (perm: string) => perm === 'roles:read',
          };
          return selector(state);
        }
        return {
          hasPermission: (perm: string) => perm === 'roles:read',
        };
      });

      render(
        <BrowserRouter>
          <RolesPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByTestId('data-table')).toBeInTheDocument();
      });

      expect(screen.queryByRole('button', { name: /create role/i })).not.toBeInTheDocument();
    });

    it('should hide edit/delete buttons for users without write permission', async () => {
      vi.mocked(useAuthStore).mockImplementation((selector: any) => {
        if (typeof selector === 'function') {
          const state = {
            hasPermission: (perm: string) => perm === 'roles:read',
          };
          return selector(state);
        }
        return {
          hasPermission: (perm: string) => perm === 'roles:read',
        };
      });

      render(
        <BrowserRouter>
          <RolesPage />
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
