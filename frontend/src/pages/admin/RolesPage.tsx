/**
 * RolesPage - Role Management Interface
 *
 * Features:
 * - Role list table
 * - Create/edit role modals
 * - Permission assignment
 * - System role protection
 */

import { useState, useEffect, useCallback } from 'react';
import { Plus, Edit, Trash2, Lock, Shield } from 'lucide-react';
import { roleApi } from '../../api/roleApi';
import type { Role, RoleCreate, RoleUpdate, Permission } from '../../types/auth';
import { DataTable, ColumnDef, SortState } from '../../components/ui/DataTable';
import { Modal, ModalCancelButton, ModalConfirmButton } from '../../components/ui/Modal';
import { TextInput, Textarea, Checkbox } from '../../components/ui/FormInput';
import { PermissionCheckbox } from '../../components/auth/PermissionCheckbox';
import { useAuthStore } from '../../stores/authStore';
import { formatApiError } from '../../utils/errorHandler';

// ============================================
// Types
// ============================================

interface RoleFormData {
  name: string;
  slug: string;
  description: string;
  permission_ids: number[];
  is_default: boolean;
}

interface RoleFormErrors {
  [key: string]: string;
}

// ============================================
// Main Component
// ============================================

export function RolesPage() {
  const { hasPermission } = useAuthStore();

  // State
  const [roles, setRoles] = useState<Role[]>([]);
  const [totalRoles, setTotalRoles] = useState(0);
  const [loading, setLoading] = useState(false);
  const [sortState, setSortState] = useState<SortState | null>(null);

  // Modal states
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [showPermissionsModal, setShowPermissionsModal] = useState(false);
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [selectedRole, setSelectedRole] = useState<Role | null>(null);

  // Form data
  const [formData, setFormData] = useState<RoleFormData>({
    name: '',
    slug: '',
    description: '',
    permission_ids: [],
    is_default: false,
  });
  const [formErrors, setFormErrors] = useState<RoleFormErrors>({});
  const [formLoading, setFormLoading] = useState(false);

  // Permissions data
  const [allPermissions, setAllPermissions] = useState<Permission[]>([]);

  // Toast notification
  const [toast, setToast] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  // ============================================
  // Data Fetching
  // ============================================

  const fetchRoles = useCallback(async () => {
    setLoading(true);
    try {
      const response = await roleApi.getRoles();
      setRoles(response.items);
      setTotalRoles(response.total);
    } catch (error) {
      showToast('error', 'Failed to load roles');
      console.error('Error fetching roles:', error);
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchPermissions = useCallback(async () => {
    try {
      const permissions = await roleApi.getPermissions();
      setAllPermissions(permissions);
    } catch (error) {
      console.error('Error fetching permissions:', error);
    }
  }, []);

  useEffect(() => {
    fetchRoles();
    fetchPermissions();
  }, [fetchRoles, fetchPermissions]);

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
    const errors: RoleFormErrors = {};

    // Name (required)
    if (!formData.name.trim()) {
      errors.name = 'Role name is required';
    } else if (formData.name.length < 2 || formData.name.length > 50) {
      errors.name = 'Role name must be 2-50 characters';
    }

    // Slug (required)
    if (!formData.slug.trim()) {
      errors.slug = 'Slug is required';
    } else if (!/^[a-z0-9-]+$/.test(formData.slug)) {
      errors.slug = 'Slug must be lowercase letters, numbers, and hyphens only';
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
      // Get permission slugs from IDs
      const permissionSlugs = allPermissions
        .filter(p => formData.permission_ids.includes(p.id))
        .map(p => `${p.resource}:${p.action}`);

      const createData: RoleCreate = {
        name: formData.name,
        slug: formData.slug,
        description: formData.description || undefined,
        organization_id: 1, // TODO: Get from current user's organization
        permissions: permissionSlugs,
      };

      await roleApi.createRole(createData);
      showToast('success', 'Role created successfully');
      setShowCreateModal(false);
      resetForm();
      fetchRoles();
    } catch (error: unknown) {
      showToast('error', formatApiError(error, 'Failed to create role'));
    } finally {
      setFormLoading(false);
    }
  };

  const handleUpdate = async () => {
    if (!selectedRole || !validateForm()) return;

    setFormLoading(true);
    try {
      const updateData: RoleUpdate = {
        name: formData.name,
        description: formData.description || undefined,
      };

      await roleApi.updateRole(selectedRole.id, updateData);
      showToast('success', 'Role updated successfully');
      setShowEditModal(false);
      resetForm();
      fetchRoles();
    } catch (error: unknown) {
      showToast('error', formatApiError(error, 'Failed to update role'));
    } finally {
      setFormLoading(false);
    }
  };

  const handleUpdatePermissions = async () => {
    if (!selectedRole) return;

    setFormLoading(true);
    try {
      await roleApi.assignPermissions(selectedRole.id, formData.permission_ids);
      showToast('success', 'Permissions updated successfully');
      setShowPermissionsModal(false);
      resetForm();
      fetchRoles();
    } catch (error: unknown) {
      showToast('error', formatApiError(error, 'Failed to update permissions'));
    } finally {
      setFormLoading(false);
    }
  };

  const handleDelete = async () => {
    if (!selectedRole) return;

    // Prevent deleting system roles
    if (selectedRole.is_system) {
      showToast('error', 'Cannot delete system roles');
      return;
    }

    setFormLoading(true);
    try {
      await roleApi.deleteRole(selectedRole.id);
      showToast('success', 'Role deleted successfully');
      setShowDeleteModal(false);
      setSelectedRole(null);
      fetchRoles();
    } catch (error: unknown) {
      showToast('error', formatApiError(error, 'Failed to delete role'));
    } finally {
      setFormLoading(false);
    }
  };

  // ============================================
  // Form Helpers
  // ============================================

  const openCreateModal = () => {
    resetForm();
    setShowCreateModal(true);
  };

  const openEditModal = (role: Role) => {
    setSelectedRole(role);
    setFormData({
      name: role.name,
      slug: role.slug,
      description: role.description || '',
      permission_ids: [],
      is_default: role.is_default,
    });
    setFormErrors({});
    setShowEditModal(true);
  };

  const openPermissionsModal = (role: Role) => {
    setSelectedRole(role);
    // Map permission slugs to IDs
    const permissionIds = allPermissions
      .filter(p => role.permissions.includes(`${p.resource}:${p.action}`))
      .map(p => p.id);
    setFormData({
      ...formData,
      permission_ids: permissionIds,
    });
    setFormErrors({});
    setShowPermissionsModal(true);
  };

  const openDeleteModal = (role: Role) => {
    setSelectedRole(role);
    setShowDeleteModal(true);
  };

  const resetForm = () => {
    setFormData({
      name: '',
      slug: '',
      description: '',
      permission_ids: [],
      is_default: false,
    });
    setFormErrors({});
    setSelectedRole(null);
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

  const columns: ColumnDef<Role>[] = [
    {
      id: 'name',
      header: 'Role Name',
      accessor: 'name',
      sortable: true,
      cell: (value, row) => (
        <div className="flex items-center gap-2">
          <div className={`
            w-8 h-8 rounded flex items-center justify-center
            ${row.is_system ? 'bg-purple-600/20' : 'bg-blue-600/20'}
          `}>
            {row.is_system ? (
              <Lock className="w-4 h-4 text-purple-400" />
            ) : (
              <Shield className="w-4 h-4 text-blue-400" />
            )}
          </div>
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
      id: 'permissions',
      header: 'Permissions',
      accessor: (row) => row.permissions.length,
      sortable: true,
      cell: (value) => (
        <span className="px-2 py-1 bg-green-600/20 text-green-400 text-xs rounded font-medium">
          {String(value)} permissions
        </span>
      ),
    },
    {
      id: 'user_count',
      header: 'Users',
      accessor: 'user_count',
      sortable: true,
      cell: (value) => (
        <span className="text-gray-300">{(value as number | undefined) || 0} users</span>
      ),
    },
    {
      id: 'is_system',
      header: 'Type',
      accessor: 'is_system',
      sortable: true,
      cell: (value) => (
        <span className={`
          px-2 py-1 text-xs rounded font-medium
          ${value
            ? 'bg-purple-600/20 text-purple-400'
            : 'bg-gray-600/20 text-gray-400'
          }
        `}>
          {value ? 'System' : 'Custom'}
        </span>
      ),
    },
    {
      id: 'is_default',
      header: 'Default',
      accessor: 'is_default',
      cell: (value) => (
        value ? (
          <span className="px-2 py-1 bg-yellow-600/20 text-yellow-400 text-xs rounded font-medium">
            Default
          </span>
        ) : null
      ),
    },
    {
      id: 'actions',
      header: 'Actions',
      accessor: () => null,
      sortable: false,
      align: 'right',
      cell: (_, row) => (
        <div className="flex items-center gap-2 justify-end">
          {hasPermission('roles:update') && (
            <>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  openPermissionsModal(row);
                }}
                className="px-2 py-1 rounded text-xs bg-blue-600/20 text-blue-400 hover:bg-blue-600/30 transition-colors"
                title="Edit permissions"
              >
                Permissions
              </button>
              {!row.is_system && (
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    openEditModal(row);
                  }}
                  className="p-1 rounded hover:bg-gray-700 transition-colors"
                  title="Edit role"
                >
                  <Edit className="w-4 h-4 text-blue-400" />
                </button>
              )}
            </>
          )}
          {hasPermission('roles:delete') && !row.is_system && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                openDeleteModal(row);
              }}
              className="p-1 rounded hover:bg-gray-700 transition-colors"
              title="Delete role"
            >
              <Trash2 className="w-4 h-4 text-red-400" />
            </button>
          )}
        </div>
      ),
    },
  ];

  // ============================================
  // Render
  // ============================================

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
          <h1 className="text-2xl font-bold text-white">Role Management</h1>
          <p className="text-gray-400 mt-1">Manage roles and their permissions</p>
        </div>
        {hasPermission('roles:create') && (
          <button
            onClick={openCreateModal}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
          >
            <Plus className="w-5 h-5" />
            Create Role
          </button>
        )}
      </div>

      {/* Info Cards */}
      <div className="grid grid-cols-3 gap-4">
        <div className="p-4 bg-gray-800 rounded-lg border border-gray-700">
          <div className="text-sm text-gray-400">Total Roles</div>
          <div className="text-2xl font-bold text-white mt-1">{totalRoles}</div>
        </div>
        <div className="p-4 bg-gray-800 rounded-lg border border-gray-700">
          <div className="text-sm text-gray-400">System Roles</div>
          <div className="text-2xl font-bold text-purple-400 mt-1">
            {roles.filter(r => r.is_system).length}
          </div>
        </div>
        <div className="p-4 bg-gray-800 rounded-lg border border-gray-700">
          <div className="text-sm text-gray-400">Custom Roles</div>
          <div className="text-2xl font-bold text-blue-400 mt-1">
            {roles.filter(r => !r.is_system).length}
          </div>
        </div>
      </div>

      {/* Roles Table */}
      <div className="bg-gray-900 rounded-lg border border-gray-800 overflow-hidden">
        <DataTable
          data={roles}
          columns={columns}
          loading={loading}
          height={600}
          sortState={sortState}
          onSortChange={setSortState}
          emptyMessage="No roles found"
        />
      </div>

      {/* Create Role Modal */}
      <Modal
        open={showCreateModal}
        onClose={() => setShowCreateModal(false)}
        title="Create Role"
        size="lg"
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
            label="Role Name"
            value={formData.name}
            onChange={(e) => handleNameChange(e.target.value)}
            error={formErrors.name}
            required
            placeholder="e.g., Data Analyst"
          />
          <TextInput
            label="Slug"
            value={formData.slug}
            onChange={(e) => setFormData({ ...formData, slug: e.target.value })}
            error={formErrors.slug}
            required
            placeholder="data-analyst"
            helperText="Lowercase letters, numbers, and hyphens only"
          />
          <Textarea
            label="Description"
            value={formData.description}
            onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            error={formErrors.description}
            placeholder="Describe this role's purpose and responsibilities"
            rows={3}
          />
          <Checkbox
            label="Set as default role for new users"
            checked={formData.is_default}
            onChange={(e) => setFormData({ ...formData, is_default: e.target.checked })}
          />
          <div className="border-t border-gray-700 pt-4">
            <label className="block text-sm font-medium text-gray-200 mb-3">
              Assign Permissions
            </label>
            <PermissionCheckbox
              permissions={allPermissions}
              selectedIds={formData.permission_ids}
              onChange={(ids) => setFormData({ ...formData, permission_ids: ids })}
            />
          </div>
        </div>
      </Modal>

      {/* Edit Role Modal */}
      <Modal
        open={showEditModal}
        onClose={() => setShowEditModal(false)}
        title="Edit Role"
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
            label="Role Name"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            error={formErrors.name}
            required
            placeholder="e.g., Data Analyst"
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
            placeholder="Describe this role's purpose and responsibilities"
            rows={3}
          />
        </div>
      </Modal>

      {/* Edit Permissions Modal */}
      <Modal
        open={showPermissionsModal}
        onClose={() => setShowPermissionsModal(false)}
        title={`Edit Permissions - ${selectedRole?.name}`}
        size="xl"
        footer={
          <>
            <ModalCancelButton onClick={() => setShowPermissionsModal(false)} />
            <ModalConfirmButton onClick={handleUpdatePermissions} loading={formLoading}>
              Save Permissions
            </ModalConfirmButton>
          </>
        }
      >
        <PermissionCheckbox
          permissions={allPermissions}
          selectedIds={formData.permission_ids}
          onChange={(ids) => setFormData({ ...formData, permission_ids: ids })}
        />
      </Modal>

      {/* Delete Confirmation Modal */}
      <Modal
        open={showDeleteModal}
        onClose={() => setShowDeleteModal(false)}
        title="Delete Role"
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
            Are you sure you want to delete role <strong>{selectedRole?.name}</strong>?
          </p>
          <p className="text-sm text-red-400">
            This action cannot be undone. Users with this role will lose associated permissions.
          </p>
          {selectedRole && (
            <div className="p-4 bg-gray-800 rounded-lg space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-400">Role Name:</span>
                <span className="text-white">{selectedRole.name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Slug:</span>
                <span className="text-white">{selectedRole.slug}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Users:</span>
                <span className="text-white">{selectedRole.user_count || 0} users</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Permissions:</span>
                <span className="text-white">{selectedRole.permissions.length} permissions</span>
              </div>
            </div>
          )}
        </div>
      </Modal>
    </div>
  );
}

export default RolesPage;
