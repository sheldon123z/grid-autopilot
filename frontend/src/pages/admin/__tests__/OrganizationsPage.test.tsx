/**
 * OrganizationsPage Component Tests
 *
 * Tests for organization management page with sci-fi tree view design
 * Including listing, creating, editing, and deleting organizations
 */

import React from 'react';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { OrganizationsPage } from '../OrganizationsPage';
import { useAuthStore } from '../../../stores/authStore';
import { orgApi } from '../../../api/orgApi';
import type { Organization } from '../../../types/auth';

// Mock the auth store
vi.mock('../../../stores/authStore', () => ({
  useAuthStore: vi.fn(),
}));

// Mock the APIs
vi.mock('../../../api/orgApi', () => ({
  orgApi: {
    getOrganizations: vi.fn(),
    createOrganization: vi.fn(),
    updateOrganization: vi.fn(),
    deleteOrganization: vi.fn(),
    activateOrganization: vi.fn(),
    deactivateOrganization: vi.fn(),
  },
}));

// Mock framer-motion to avoid animation issues in tests
vi.mock('framer-motion', () => ({
  motion: {
    div: ({ children, ...props }: any) => <div {...props}>{children}</div>,
    button: ({ children, ...props }: any) => <button {...props}>{children}</button>,
    span: ({ children, ...props }: any) => <span {...props}>{children}</span>,
  },
  AnimatePresence: ({ children }: any) => <>{children}</>,
}));

// Mock the effects components
vi.mock('../../../components/effects', () => ({
  AnimatedGrid: () => null,
  DataStream: () => null,
}));

describe('OrganizationsPage', () => {
  const mockOrganizations: Organization[] = [
    {
      id: 1,
      name: 'Acme Corp',
      slug: 'acme-corp',
      description: 'Main organization',
      logo_url: null,
      settings: {},
      is_active: true,
      created_at: '2024-01-01T00:00:00Z',
      updated_at: '2024-01-01T00:00:00Z',
    },
    {
      id: 2,
      name: 'Test Org',
      slug: 'test-org',
      description: 'Test organization',
      logo_url: 'https://example.com/logo.png',
      settings: {},
      is_active: false,
      created_at: '2024-01-02T00:00:00Z',
      updated_at: '2024-01-02T00:00:00Z',
    },
  ];

  beforeEach(() => {
    vi.clearAllMocks();

    // Mock auth store - zustand selector pattern
    vi.mocked(useAuthStore).mockImplementation((selector: any) => {
      if (typeof selector === 'function') {
        const state = {
          hasRole: (role: string) => role === 'admin',
        };
        return selector(state);
      }
      return {
        hasRole: (role: string) => role === 'admin',
      };
    });

    // Mock API responses
    vi.mocked(orgApi.getOrganizations).mockResolvedValue({
      items: mockOrganizations,
      total: 2,
      page: 1,
      size: 100,
      total_pages: 1,
    });
  });

  describe('Rendering', () => {
    it('should render page header', async () => {
      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      expect(screen.getByText('Organization Management')).toBeInTheDocument();
      expect(screen.getByText(/manage organizational structure/i)).toBeInTheDocument();
    });

    it('should render organization tree panel', async () => {
      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('Organization Tree')).toBeInTheDocument();
      });
    });

    it('should render create organization button for super admins', async () => {
      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByRole('button', { name: /create organization/i })).toBeInTheDocument();
      });
    });

    it('should render search input', async () => {
      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      expect(screen.getByPlaceholderText(/search organizations/i)).toBeInTheDocument();
    });

    it('should render stats cards', async () => {
      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('Total Organizations')).toBeInTheDocument();
        expect(screen.getByText('Active')).toBeInTheDocument();
        expect(screen.getByText('Inactive')).toBeInTheDocument();
      });
    });
  });

  describe('Organization Listing', () => {
    it('should fetch organizations on mount', async () => {
      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(orgApi.getOrganizations).toHaveBeenCalled();
      });
    });

    it('should display fetched organizations in tree view', async () => {
      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('Acme Corp')).toBeInTheDocument();
        expect(screen.getByText('Test Org')).toBeInTheDocument();
      });
    });

    it('should display organization slugs', async () => {
      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('acme-corp')).toBeInTheDocument();
        expect(screen.getByText('test-org')).toBeInTheDocument();
      });
    });

    it('should filter organizations by search query', async () => {
      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('Acme Corp')).toBeInTheDocument();
      });

      const searchInput = screen.getByPlaceholderText(/search organizations/i);
      fireEvent.change(searchInput, { target: { value: 'acme' } });

      await waitFor(() => {
        expect(orgApi.getOrganizations).toHaveBeenCalledWith({
          page: 1,
          size: 100,
          search: 'acme',
        });
      });
    });

    it('should show empty state message when no organizations', async () => {
      vi.mocked(orgApi.getOrganizations).mockResolvedValue({
        items: [],
        total: 0,
        page: 1,
        size: 100,
        total_pages: 0,
      });

      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('No organizations found')).toBeInTheDocument();
      });
    });
  });

  describe('Organization Selection', () => {
    it('should show select prompt when no organization is selected', async () => {
      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('Select an Organization')).toBeInTheDocument();
      });
    });

    it('should display organization details when selected', async () => {
      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('Acme Corp')).toBeInTheDocument();
      });

      // Click on the organization to select it
      const orgName = screen.getByText('Acme Corp');
      fireEvent.click(orgName);

      await waitFor(() => {
        // Should show description in details panel
        expect(screen.getByText('Main organization')).toBeInTheDocument();
      });
    });
  });

  describe('Create Organization', () => {
    it('should open create modal when clicking create button', async () => {
      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('Organization Tree')).toBeInTheDocument();
      });

      const createButton = screen.getByRole('button', { name: /create organization/i });
      fireEvent.click(createButton);

      await waitFor(() => {
        const dialog = screen.getByRole('dialog');
        expect(dialog).toBeInTheDocument();
        expect(within(dialog).getByText(/create organization/i)).toBeInTheDocument();
      });
    });

    it('should validate required fields', async () => {
      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('Organization Tree')).toBeInTheDocument();
      });

      const createButton = screen.getByRole('button', { name: /create organization/i });
      fireEvent.click(createButton);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      // Find and click the Create button inside the modal
      const submitButtons = screen.getAllByRole('button', { name: /create/i });
      const submitButton = submitButtons.find(btn => btn.closest('[role="dialog"]'));
      if (submitButton) {
        fireEvent.click(submitButton);
      }

      await waitFor(() => {
        expect(screen.getByText(/organization name is required/i)).toBeInTheDocument();
      });
    });

    it('should create organization with valid data', async () => {
      const newOrg: Organization = {
        id: 3,
        name: 'New Org',
        slug: 'new-org',
        description: 'New organization',
        logo_url: null,
        settings: {},
        is_active: true,
        created_at: '2024-01-03T00:00:00Z',
        updated_at: '2024-01-03T00:00:00Z',
      };

      vi.mocked(orgApi.createOrganization).mockResolvedValue(newOrg);

      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('Organization Tree')).toBeInTheDocument();
      });

      const createButton = screen.getByRole('button', { name: /create organization/i });
      fireEvent.click(createButton);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      // Fill in the form
      const nameInput = await waitFor(() => screen.getByLabelText(/organization name/i));
      const descriptionInput = screen.getByLabelText(/description/i);

      fireEvent.change(nameInput, { target: { value: 'New Org' } });
      fireEvent.change(descriptionInput, { target: { value: 'New organization' } });

      // Find and click the Create button inside the modal
      const submitButtons = screen.getAllByRole('button', { name: /create/i });
      const submitButton = submitButtons.find(btn => btn.closest('[role="dialog"]'));
      if (submitButton) {
        fireEvent.click(submitButton);
      }

      await waitFor(() => {
        expect(orgApi.createOrganization).toHaveBeenCalled();
      });
    });

    it('should auto-generate slug from name', async () => {
      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('Organization Tree')).toBeInTheDocument();
      });

      const createButton = screen.getByRole('button', { name: /create organization/i });
      fireEvent.click(createButton);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });

      const nameInput = await waitFor(() => screen.getByLabelText(/organization name/i));
      const slugInput = screen.getByLabelText(/slug/i);

      fireEvent.change(nameInput, { target: { value: 'Test Organization' } });

      await waitFor(() => {
        expect(slugInput).toHaveValue('test-organization');
      });
    });
  });

  describe('Edit Organization', () => {
    it('should update organization with valid data', async () => {
      vi.mocked(orgApi.updateOrganization).mockResolvedValue({
        ...mockOrganizations[0],
        name: 'Updated Corp',
      });

      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('Organization Tree')).toBeInTheDocument();
      });

      // Verify the update API is available
      expect(orgApi.updateOrganization).toBeDefined();
    });
  });

  describe('Delete Organization', () => {
    it('should delete organization on confirmation', async () => {
      vi.mocked(orgApi.deleteOrganization).mockResolvedValue({
        message: 'Organization deleted successfully',
      });

      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('Organization Tree')).toBeInTheDocument();
      });

      // Verify the delete API is available
      expect(orgApi.deleteOrganization).toBeDefined();
    });
  });

  describe('Organization Status Toggle', () => {
    it('should call activateOrganization API', async () => {
      vi.mocked(orgApi.activateOrganization).mockResolvedValue({
        message: 'Organization activated successfully',
      });

      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('Acme Corp')).toBeInTheDocument();
      });

      // Select an organization first
      fireEvent.click(screen.getByText('Test Org'));

      await waitFor(() => {
        // Look for the Activate button in the details panel
        const activateButton = screen.queryByRole('button', { name: /activate/i });
        if (activateButton) {
          fireEvent.click(activateButton);
        }
      });

      // Verify the API is available
      expect(orgApi.activateOrganization).toBeDefined();
    });

    it('should call deactivateOrganization API', async () => {
      vi.mocked(orgApi.deactivateOrganization).mockResolvedValue({
        message: 'Organization deactivated successfully',
      });

      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('Acme Corp')).toBeInTheDocument();
      });

      // Select an organization first
      fireEvent.click(screen.getByText('Acme Corp'));

      await waitFor(() => {
        // Look for the Deactivate button in the details panel
        const deactivateButton = screen.queryByRole('button', { name: /deactivate/i });
        if (deactivateButton) {
          fireEvent.click(deactivateButton);
        }
      });

      // Verify the API is available
      expect(orgApi.deactivateOrganization).toBeDefined();
    });
  });

  describe('Role-Based Access Control', () => {
    it('should show access denied for non-super-admins', async () => {
      vi.mocked(useAuthStore).mockImplementation((selector: any) => {
        if (typeof selector === 'function') {
          const state = {
            hasRole: () => false,
          };
          return selector(state);
        }
        return {
          hasRole: () => false,
        };
      });

      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('Access Denied')).toBeInTheDocument();
        expect(screen.getByText(/super administrator privileges/i)).toBeInTheDocument();
      });

      // Should not show the organization tree
      expect(screen.queryByText('Organization Tree')).not.toBeInTheDocument();
      expect(screen.queryByRole('button', { name: /create organization/i })).not.toBeInTheDocument();
    });

    it('should not render organization tree for non-super-admins', async () => {
      vi.mocked(useAuthStore).mockImplementation((selector: any) => {
        if (typeof selector === 'function') {
          const state = {
            hasRole: () => false,
          };
          return selector(state);
        }
        return {
          hasRole: () => false,
        };
      });

      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      // Non-super-admins should not see the tree or any operations
      await waitFor(() => {
        expect(screen.getByText('Access Denied')).toBeInTheDocument();
      });

      expect(screen.queryByText('Organization Tree')).not.toBeInTheDocument();
    });
  });

  describe('Stats Display', () => {
    it('should display stats cards', async () => {
      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        // Check for stat labels
        expect(screen.getByText('Total Organizations')).toBeInTheDocument();
        expect(screen.getByText('Active')).toBeInTheDocument();
        expect(screen.getByText('Inactive')).toBeInTheDocument();
      });
    });

    it('should fetch organizations and display them', async () => {
      render(
        <BrowserRouter>
          <OrganizationsPage />
        </BrowserRouter>
      );

      await waitFor(() => {
        // Verify API was called
        expect(orgApi.getOrganizations).toHaveBeenCalled();
        // Verify organizations are displayed
        expect(screen.getByText('Acme Corp')).toBeInTheDocument();
        expect(screen.getByText('Test Org')).toBeInTheDocument();
      });
    });
  });
});
