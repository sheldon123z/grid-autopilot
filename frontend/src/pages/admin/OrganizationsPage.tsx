/**
 * OrganizationsPage - Organization Management Interface
 *
 * Features:
 * - Organization list table with search
 * - Create/edit organization modals
 * - Activate/deactivate toggle
 * - Delete confirmation
 */

import { useState, useEffect, useCallback } from 'react';
import { Plus, Edit, Trash2, Building2, Search } from 'lucide-react';
import { orgApi } from '../../api/orgApi';
import type { Organization, OrganizationCreate, OrganizationUpdate } from '../../types/auth';
import { DataTable, ColumnDef, SortState } from '../../components/ui/DataTable';
import { Modal, ModalCancelButton, ModalConfirmButton } from '../../components/ui/Modal';
import { TextInput, Textarea } from '../../components/ui/FormInput';
import { useAuthStore } from '../../stores/authStore';
import { formatApiError } from '../../utils/errorHandler';

// ============================================
// Types
// ============================================

interface OrgFormData {
  name: string;
  slug: string;
  description: string;
  logo_url: string;
}

interface OrgFormErrors {
  [key: string]: string;
}

// ============================================
// Main Component
// ============================================

export function OrganizationsPage() {
  const { hasRole } = useAuthStore();

  // State
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [totalOrgs, setTotalOrgs] = useState(0);
  const [loading, setLoading] = useState(false);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(20);
  const [searchQuery, setSearchQuery] = useState('');
  const [sortState, setSortState] = useState<SortState | null>(null);

  // Modal states
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [selectedOrg, setSelectedOrg] = useState<Organization | null>(null);

  // Form data
  const [formData, setFormData] = useState<OrgFormData>({
    name: '',
    slug: '',
    description: '',
    logo_url: '',
  });
  const [formErrors, setFormErrors] = useState<OrgFormErrors>({});
  const [formLoading, setFormLoading] = useState(false);

  // Toast notification
  const [toast, setToast] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  // Check if user has super admin access
  const isSuperAdmin = hasRole('admin');

  // ============================================
  // Data Fetching
  // ============================================

  const fetchOrganizations = useCallback(async () => {
    setLoading(true);
    try {
      const response = await orgApi.getOrganizations({
        page,
        size: pageSize,
        search: searchQuery || undefined,
      });
      setOrganizations(response.items);
      setTotalOrgs(response.total);
    } catch (error) {
      showToast('error', 'Failed to load organizations');
      console.error('Error fetching organizations:', error);
    } finally {
      setLoading(false);
    }
  }, [page, pageSize, searchQuery]);

  useEffect(() => {
    fetchOrganizations();
  }, [fetchOrganizations]);

  // ============================================
  // Toast Helper
  // ============================================

  const showToast = (type: 'success' | 'error', message: string) => {
    setToast({ type, message });
    setTimeout(() => setToast(null), 3000);
  };

  // ============================================
  // Form Validation
  // ============================================

  const validateForm = (): boolean => {
    const errors: OrgFormErrors = {};

    // Name (required)
    if (!formData.name.trim()) {
      errors.name = 'Organization name is required';
    } else if (formData.name.length < 2 || formData.name.length > 100) {
      errors.name = 'Organization name must be 2-100 characters';
    }

    // Slug (required)
    if (!formData.slug.trim()) {
      errors.slug = 'Slug is required';
    } else if (!/^[a-z0-9-]+$/.test(formData.slug)) {
      errors.slug = 'Slug must be lowercase letters, numbers, and hyphens only';
    }

    // Logo URL (optional, but validate format if provided)
    if (formData.logo_url && !/^https?:\/\/.+/.test(formData.logo_url)) {
      errors.logo_url = 'Logo URL must be a valid HTTP(S) URL';
    }

    setFormErrors(errors);
    return Object.keys(errors).length === 0;
  };

  // ============================================
  // CRUD Operations
  // ============================================

  const handleCreate = async () => {
    if (!validateForm()) return;

    setFormLoading(true);
    try {
      const createData: OrganizationCreate = {
        name: formData.name,
        slug: formData.slug,
        description: formData.description || undefined,
        logo_url: formData.logo_url || undefined,
      };

      await orgApi.createOrganization(createData);
      showToast('success', 'Organization created successfully');
      setShowCreateModal(false);
      resetForm();
      fetchOrganizations();
    } catch (error: unknown) {
      showToast('error', formatApiError(error, 'Failed to create organization'));
    } finally {
      setFormLoading(false);
    }
  };

  const handleUpdate = async () => {
    if (!selectedOrg || !validateForm()) return;

    setFormLoading(true);
    try {
      const updateData: OrganizationUpdate = {
        name: formData.name,
        description: formData.description || undefined,
        logo_url: formData.logo_url || undefined,
      };

      await orgApi.updateOrganization(selectedOrg.id, updateData);
      showToast('success', 'Organization updated successfully');
      setShowEditModal(false);
      resetForm();
      fetchOrganizations();
    } catch (error: unknown) {
      showToast('error', formatApiError(error, 'Failed to update organization'));
    } finally {
      setFormLoading(false);
    }
  };

  const handleDelete = async () => {
    if (!selectedOrg) return;

    setFormLoading(true);
    try {
      await orgApi.deleteOrganization(selectedOrg.id);
      showToast('success', 'Organization deleted successfully');
      setShowDeleteModal(false);
      setSelectedOrg(null);
      fetchOrganizations();
    } catch (error: unknown) {
      showToast('error', formatApiError(error, 'Failed to delete organization'));
    } finally {
      setFormLoading(false);
    }
  };

  const handleToggleStatus = async (org: Organization) => {
    try {
      if (org.is_active) {
        await orgApi.deactivateOrganization(org.id);
      } else {
        await orgApi.activateOrganization(org.id);
      }
      showToast('success', `Organization ${org.is_active ? 'deactivated' : 'activated'} successfully`);
      fetchOrganizations();
    } catch (error: unknown) {
      showToast('error', formatApiError(error, 'Failed to update organization status'));
    }
  };

  // ============================================
  // Form Helpers
  // ============================================

  const openCreateModal = () => {
    resetForm();
    setShowCreateModal(true);
  };

  const openEditModal = (org: Organization) => {
    setSelectedOrg(org);
    setFormData({
      name: org.name,
      slug: org.slug,
      description: org.description || '',
      logo_url: org.logo_url || '',
    });
    setFormErrors({});
    setShowEditModal(true);
  };

  const openDeleteModal = (org: Organization) => {
    setSelectedOrg(org);
    setShowDeleteModal(true);
  };

  const resetForm = () => {
    setFormData({
      name: '',
      slug: '',
      description: '',
      logo_url: '',
    });
    setFormErrors({});
    setSelectedOrg(null);
  };

  // Auto-generate slug from name
  const handleNameChange = (name: string) => {
    setFormData({
      ...formData,
      name,
      slug: name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''),
    });
  };

  // ============================================
  // Table Configuration
  // ============================================

  const columns: ColumnDef<Organization>[] = [
    {
      id: 'name',
      header: 'Organization',
      accessor: 'name',
      sortable: true,
      cell: (value, row) => (
        <div className="flex items-center gap-3">
          {row.logo_url ? (
            <img src={row.logo_url} alt={row.name} className="w-10 h-10 rounded object-cover" />
          ) : (
            <div className="w-10 h-10 rounded bg-blue-600/20 flex items-center justify-center">
              <Building2 className="w-5 h-5 text-blue-400" />
            </div>
          )}
          <div>
            <div className="text-white font-medium">{String(value)}</div>
            <div className="text-xs text-gray-400">{row.slug}</div>
          </div>
        </div>
      ),
    },
    {
      id: 'description',
      header: 'Description',
      accessor: 'description',
      cell: (value) => (
        <span className="text-gray-300">{(value as string | null) || '-'}</span>
      ),
    },
    {
      id: 'is_active',
      header: 'Status',
      accessor: 'is_active',
      sortable: true,
      cell: (value, row) => (
        <button
          onClick={(e) => {
            e.stopPropagation();
            handleToggleStatus(row);
          }}
          disabled={!isSuperAdmin}
          className={`
            px-2 py-1 rounded text-xs font-medium transition-colors
            ${value
              ? 'bg-green-600/20 text-green-400 hover:bg-green-600/30'
              : 'bg-gray-600/20 text-gray-400 hover:bg-gray-600/30'
            }
            disabled:opacity-50 disabled:cursor-not-allowed
          `}
        >
          {value ? 'Active' : 'Inactive'}
        </button>
      ),
    },
    {
      id: 'created_at',
      header: 'Created',
      accessor: 'created_at',
      sortable: true,
      cell: (value) => new Date(value as string).toLocaleDateString(),
    },
    {
      id: 'actions',
      header: 'Actions',
      accessor: () => null,
      sortable: false,
      align: 'right',
      cell: (_, row) => (
        <div className="flex items-center gap-2 justify-end">
          {isSuperAdmin && (
            <>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  openEditModal(row);
                }}
                className="p-1 rounded hover:bg-gray-700 transition-colors"
                title="Edit organization"
              >
                <Edit className="w-4 h-4 text-blue-400" />
              </button>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  openDeleteModal(row);
                }}
                className="p-1 rounded hover:bg-gray-700 transition-colors"
                title="Delete organization"
              >
                <Trash2 className="w-4 h-4 text-red-400" />
              </button>
            </>
          )}
        </div>
      ),
    },
  ];

  // ============================================
  // Render
  // ============================================

  if (!isSuperAdmin) {
    return (
      <div className="flex flex-col items-center justify-center h-[60vh] text-center p-6">
        <div className="w-16 h-16 rounded-2xl bg-red-600/20 flex items-center justify-center mb-6">
          <span className="text-2xl">🔒</span>
        </div>
        <h1 className="text-2xl font-bold text-white mb-2">Access Denied</h1>
        <p className="text-gray-400 max-w-md">
          You need super administrator privileges to access organization management.
        </p>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      {/* Toast Notification */}
      {toast && (
        <div
          className={`
            fixed top-4 right-4 z-50 px-4 py-3 rounded-lg shadow-lg
            ${toast.type === 'success' ? 'bg-green-600 text-white' : 'bg-red-600 text-white'}
            animate-in slide-in-from-top duration-300
          `}
        >
          {toast.message}
        </div>
      )}

      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Organization Management</h1>
          <p className="text-gray-400 mt-1">Manage organizations and their settings</p>
        </div>
        <button
          onClick={openCreateModal}
          className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
        >
          <Plus className="w-5 h-5" />
          Create Organization
        </button>
      </div>

      {/* Info Cards */}
      <div className="grid grid-cols-3 gap-4">
        <div className="p-4 bg-gray-800 rounded-lg border border-gray-700">
          <div className="text-sm text-gray-400">Total Organizations</div>
          <div className="text-2xl font-bold text-white mt-1">{totalOrgs}</div>
        </div>
        <div className="p-4 bg-gray-800 rounded-lg border border-gray-700">
          <div className="text-sm text-gray-400">Active</div>
          <div className="text-2xl font-bold text-green-400 mt-1">
            {organizations.filter(o => o.is_active).length}
          </div>
        </div>
        <div className="p-4 bg-gray-800 rounded-lg border border-gray-700">
          <div className="text-sm text-gray-400">Inactive</div>
          <div className="text-2xl font-bold text-gray-400 mt-1">
            {organizations.filter(o => !o.is_active).length}
          </div>
        </div>
      </div>

      {/* Search */}
      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
        <input
          type="text"
          placeholder="Search organizations..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="w-full pl-10 pr-4 py-2 bg-gray-800 border border-gray-700 rounded-lg text-white placeholder:text-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      {/* Organizations Table */}
      <div className="bg-gray-900 rounded-lg border border-gray-800 overflow-hidden">
        <DataTable
          data={organizations}
          columns={columns}
          loading={loading}
          height={600}
          sortState={sortState}
          onSortChange={setSortState}
          emptyMessage="No organizations found"
        />
      </div>

      {/* Pagination */}
      <div className="flex items-center justify-between text-sm text-gray-400">
        <span>
          Showing {organizations.length} of {totalOrgs} organizations
        </span>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setPage(p => Math.max(1, p - 1))}
            disabled={page === 1}
            className="px-3 py-1 bg-gray-800 border border-gray-700 rounded hover:bg-gray-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Previous
          </button>
          <span className="px-3">Page {page}</span>
          <button
            onClick={() => setPage(p => p + 1)}
            disabled={organizations.length < pageSize}
            className="px-3 py-1 bg-gray-800 border border-gray-700 rounded hover:bg-gray-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Next
          </button>
        </div>
      </div>

      {/* Create Organization Modal */}
      <Modal
        open={showCreateModal}
        onClose={() => setShowCreateModal(false)}
        title="Create Organization"
        size="md"
        footer={
          <>
            <ModalCancelButton onClick={() => setShowCreateModal(false)} />
            <ModalConfirmButton onClick={handleCreate} loading={formLoading}>
              Create
            </ModalConfirmButton>
          </>
        }
      >
        <div className="space-y-4">
          <TextInput
            label="Organization Name"
            value={formData.name}
            onChange={(e) => handleNameChange(e.target.value)}
            error={formErrors.name}
            required
            placeholder="e.g., State Grid Corporation"
          />
          <TextInput
            label="Slug"
            value={formData.slug}
            onChange={(e) => setFormData({ ...formData, slug: e.target.value })}
            error={formErrors.slug}
            required
            placeholder="state-grid-corp"
            helperText="Used in URLs - lowercase letters, numbers, and hyphens only"
          />
          <Textarea
            label="Description"
            value={formData.description}
            onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            error={formErrors.description}
            placeholder="Brief description of the organization"
            rows={3}
          />
          <TextInput
            label="Logo URL"
            value={formData.logo_url}
            onChange={(e) => setFormData({ ...formData, logo_url: e.target.value })}
            error={formErrors.logo_url}
            placeholder="https://example.com/logo.png"
            helperText="Optional - HTTP(S) URL to organization logo"
          />
        </div>
      </Modal>

      {/* Edit Organization Modal */}
      <Modal
        open={showEditModal}
        onClose={() => setShowEditModal(false)}
        title="Edit Organization"
        size="md"
        footer={
          <>
            <ModalCancelButton onClick={() => setShowEditModal(false)} />
            <ModalConfirmButton onClick={handleUpdate} loading={formLoading}>
              Update
            </ModalConfirmButton>
          </>
        }
      >
        <div className="space-y-4">
          <TextInput
            label="Organization Name"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            error={formErrors.name}
            required
            placeholder="e.g., State Grid Corporation"
          />
          <TextInput
            label="Slug"
            value={formData.slug}
            disabled
            helperText="Slug cannot be changed"
          />
          <Textarea
            label="Description"
            value={formData.description}
            onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            error={formErrors.description}
            placeholder="Brief description of the organization"
            rows={3}
          />
          <TextInput
            label="Logo URL"
            value={formData.logo_url}
            onChange={(e) => setFormData({ ...formData, logo_url: e.target.value })}
            error={formErrors.logo_url}
            placeholder="https://example.com/logo.png"
            helperText="Optional - HTTP(S) URL to organization logo"
          />
        </div>
      </Modal>

      {/* Delete Confirmation Modal */}
      <Modal
        open={showDeleteModal}
        onClose={() => setShowDeleteModal(false)}
        title="Delete Organization"
        size="sm"
        footer={
          <>
            <ModalCancelButton onClick={() => setShowDeleteModal(false)} />
            <ModalConfirmButton onClick={handleDelete} loading={formLoading} variant="danger">
              Delete
            </ModalConfirmButton>
          </>
        }
      >
        <div className="space-y-4">
          <p className="text-gray-300">
            Are you sure you want to delete organization <strong>{selectedOrg?.name}</strong>?
          </p>
          <p className="text-sm text-red-400">
            This action cannot be undone. All users and data associated with this organization will be affected.
          </p>
          {selectedOrg && (
            <div className="p-4 bg-gray-800 rounded-lg space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-400">Name:</span>
                <span className="text-white">{selectedOrg.name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Slug:</span>
                <span className="text-white">{selectedOrg.slug}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Status:</span>
                <span className={selectedOrg.is_active ? 'text-green-400' : 'text-gray-400'}>
                  {selectedOrg.is_active ? 'Active' : 'Inactive'}
                </span>
              </div>
            </div>
          )}
        </div>
      </Modal>
    </div>
  );
}

export default OrganizationsPage;
