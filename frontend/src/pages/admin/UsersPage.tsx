/**
 * UsersPage - User Management Interface
 *
 * Features:
 * - User list table with pagination and search
 * - Create/edit user modals
 * - Delete confirmation
 * - Activate/deactivate toggle
 * - Role assignment
 */

import { useState, useEffect, useCallback, useMemo } from 'react';
import { Plus, Edit, Trash2, Search, Filter } from 'lucide-react';
import { userApi, UserFilters } from '../../api/userApi';
import { roleApi } from '../../api/roleApi';
import { orgApi } from '../../api/orgApi';
import type { User, UserCreate, UserUpdate, Role, Organization } from '../../types/auth';
import { DataTable, ColumnDef, SortState } from '../../components/ui/DataTable';
import { Modal, ModalCancelButton, ModalConfirmButton } from '../../components/ui/Modal';
import { TextInput, PasswordInput, Select } from '../../components/ui/FormInput';
import { MultiSelect, MultiSelectOption } from '../../components/ui/MultiSelect';
import { PasswordStrength } from '../../components/auth/PasswordStrength';
import { validatePassword } from '../../utils/passwordStrength';
import { useAuthStore } from '../../stores/authStore';
import { formatApiError } from '../../utils/errorHandler';

// ============================================
// Types
// ============================================

interface UserFormData {
  username: string;
  email: string;
  full_name: string;
  phone: string;
  password: string;
  confirm_password: string;
  organization_id: number | string;
  role_ids: number[];
}

interface UserFormErrors {
  [key: string]: string;
}

// ============================================
// Main Component
// ============================================

export function UsersPage() {
  const { hasPermission, user: currentUser } = useAuthStore();

  // State
  const [users, setUsers] = useState<User[]>([]);
  const [totalUsers, setTotalUsers] = useState(0);
  const [loading, setLoading] = useState(false);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(20);
  const [searchQuery, setSearchQuery] = useState('');
  const [sortState, setSortState] = useState<SortState | null>(null);

  // Modal states
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [selectedUser, setSelectedUser] = useState<User | null>(null);

  // Form data
  const [formData, setFormData] = useState<UserFormData>({
    username: '',
    email: '',
    full_name: '',
    phone: '',
    password: '',
    confirm_password: '',
    organization_id: '',
    role_ids: [],
  });
  const [formErrors, setFormErrors] = useState<UserFormErrors>({});
  const [formLoading, setFormLoading] = useState(false);

  // Lookup data
  const [roles, setRoles] = useState<Role[]>([]);
  const [organizations, setOrganizations] = useState<Organization[]>([]);

  // Toast notification
  const [toast, setToast] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  // ============================================
  // Data Fetching
  // ============================================

  const fetchUsers = useCallback(async () => {
    setLoading(true);
    try {
      const response = await userApi.getUsers({
        page,
        size: pageSize,
        search: searchQuery || undefined,
      });
      setUsers(response.items);
      setTotalUsers(response.total);
    } catch (error) {
      showToast('error', 'Failed to load users');
      console.error('Error fetching users:', error);
    } finally {
      setLoading(false);
    }
  }, [page, pageSize, searchQuery]);

  const fetchRoles = useCallback(async () => {
    try {
      const response = await roleApi.getRoles();
      setRoles(response.items);
    } catch (error) {
      console.error('Error fetching roles:', error);
    }
  }, []);

  const fetchOrganizations = useCallback(async () => {
    try {
      const response = await orgApi.getOrganizations();
      setOrganizations(response.items);
    } catch (error) {
      console.error('Error fetching organizations:', error);
    }
  }, []);

  useEffect(() => {
    fetchUsers();
  }, [fetchUsers]);

  useEffect(() => {
    fetchRoles();
    fetchOrganizations();
  }, [fetchRoles, fetchOrganizations]);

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

  const validateForm = (isEdit: boolean): boolean => {
    const errors: UserFormErrors = {};

    // Username (required for create)
    if (!isEdit && !formData.username.trim()) {
      errors.username = 'Username is required';
    } else if (!isEdit && (formData.username.length < 3 || formData.username.length > 100)) {
      errors.username = 'Username must be 3-100 characters';
    }

    // Email (required)
    if (!formData.email.trim()) {
      errors.email = 'Email is required';
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email)) {
      errors.email = 'Invalid email format';
    }

    // Password (required for create)
    if (!isEdit && !formData.password) {
      errors.password = 'Password is required';
    } else if (!isEdit && formData.password) {
      const passwordValidation = validatePassword(formData.password);
      if (!passwordValidation.isValid) {
        errors.password = passwordValidation.feedback[0] || 'Password is too weak';
      }
    }

    // Confirm password (required for create)
    if (!isEdit && formData.password !== formData.confirm_password) {
      errors.confirm_password = 'Passwords do not match';
    }

    // Organization (required)
    if (!formData.organization_id) {
      errors.organization_id = 'Organization is required';
    }

    // Role (at least one)
    if (formData.role_ids.length === 0) {
      errors.role_ids = 'At least one role is required';
    }

    setFormErrors(errors);
    return Object.keys(errors).length === 0;
  };

  // ============================================
  // CRUD Operations
  // ============================================

  const handleCreate = async () => {
    if (!validateForm(false)) return;

    setFormLoading(true);
    try {
      const createData: UserCreate = {
        username: formData.username,
        email: formData.email,
        full_name: formData.full_name || undefined,
        phone: formData.phone || undefined,
        password: formData.password,
        organization_id: Number(formData.organization_id),
        role_ids: formData.role_ids,
      };

      await userApi.createUser(createData);
      showToast('success', 'User created successfully');
      setShowCreateModal(false);
      resetForm();
      fetchUsers();
    } catch (error: unknown) {
      showToast('error', formatApiError(error, 'Failed to create user'));
    } finally {
      setFormLoading(false);
    }
  };

  const handleUpdate = async () => {
    if (!selectedUser || !validateForm(true)) return;

    setFormLoading(true);
    try {
      const updateData: UserUpdate = {
        email: formData.email,
        full_name: formData.full_name || undefined,
        phone: formData.phone || undefined,
        role_ids: formData.role_ids,
      };

      await userApi.updateUser(selectedUser.id, updateData);
      showToast('success', 'User updated successfully');
      setShowEditModal(false);
      resetForm();
      fetchUsers();
    } catch (error: unknown) {
      showToast('error', formatApiError(error, 'Failed to update user'));
    } finally {
      setFormLoading(false);
    }
  };

  const handleDelete = async () => {
    if (!selectedUser) return;

    // Prevent self-deletion
    if (selectedUser.id === currentUser?.id) {
      showToast('error', 'Cannot delete your own account');
      return;
    }

    setFormLoading(true);
    try {
      await userApi.deleteUser(selectedUser.id);
      showToast('success', 'User deleted successfully');
      setShowDeleteModal(false);
      setSelectedUser(null);
      fetchUsers();
    } catch (error: unknown) {
      showToast('error', formatApiError(error, 'Failed to delete user'));
    } finally {
      setFormLoading(false);
    }
  };

  const handleToggleStatus = async (user: User) => {
    // Prevent self-deactivation
    if (user.id === currentUser?.id) {
      showToast('error', 'Cannot deactivate your own account');
      return;
    }

    try {
      await userApi.toggleUserStatus(user.id, !user.is_active);
      showToast('success', `User ${user.is_active ? 'deactivated' : 'activated'} successfully`);
      fetchUsers();
    } catch (error: unknown) {
      showToast('error', formatApiError(error, 'Failed to update user status'));
    }
  };

  // ============================================
  // Form Helpers
  // ============================================

  const openCreateModal = () => {
    resetForm();
    setShowCreateModal(true);
  };

  const openEditModal = (user: User) => {
    setSelectedUser(user);
    setFormData({
      username: user.username,
      email: user.email,
      full_name: user.full_name || '',
      phone: user.phone || '',
      password: '',
      confirm_password: '',
      organization_id: user.organization_id,
      role_ids: user.roles?.map(r => r.id) || [],
    });
    setFormErrors({});
    setShowEditModal(true);
  };

  const openDeleteModal = (user: User) => {
    setSelectedUser(user);
    setShowDeleteModal(true);
  };

  const resetForm = () => {
    setFormData({
      username: '',
      email: '',
      full_name: '',
      phone: '',
      password: '',
      confirm_password: '',
      organization_id: '',
      role_ids: [],
    });
    setFormErrors({});
    setSelectedUser(null);
  };

  // ============================================
  // Table Configuration
  // ============================================

  const roleOptions: MultiSelectOption[] = useMemo(
    () => roles.map(role => ({ value: role.id, label: role.name })),
    [roles]
  );

  const orgOptions = useMemo(
    () => organizations.map(org => ({ value: org.id, label: org.name })),
    [organizations]
  );

  const columns: ColumnDef<User>[] = [
    {
      id: 'username',
      header: 'Username',
      accessor: 'username',
      sortable: true,
      cell: (value, row) => (
        <div className="flex items-center gap-2">
          {row.avatar_url ? (
            <img src={row.avatar_url} alt={row.username} className="w-8 h-8 rounded-full" />
          ) : (
            <div className="w-8 h-8 rounded-full bg-blue-600 flex items-center justify-center text-white font-medium">
              {row.username.charAt(0).toUpperCase()}
            </div>
          )}
          <span>{String(value)}</span>
        </div>
      ),
    },
    {
      id: 'email',
      header: 'Email',
      accessor: 'email',
      sortable: true,
    },
    {
      id: 'full_name',
      header: 'Full Name',
      accessor: 'full_name',
      cell: (value) => (value as string | null) || '-',
    },
    {
      id: 'roles',
      header: 'Roles',
      accessor: (row) => row.roles?.map(r => r.name).join(', ') || '-',
      cell: (_, row) => (
        <div className="flex flex-wrap gap-1">
          {row.roles?.map(role => (
            <span key={role.id} className="px-2 py-0.5 bg-blue-600/20 text-blue-400 text-xs rounded">
              {role.name}
            </span>
          ))}
        </div>
      ),
    },
    {
      id: 'is_active',
      header: 'Status',
      accessor: 'is_active',
      sortable: true,
      cell: (value, row) => (
        <button
          data-testid={value ? 'deactivate-button' : 'activate-button'}
          onClick={(e) => {
            e.stopPropagation();
            handleToggleStatus(row);
          }}
          disabled={!hasPermission('users:update') || row.id === currentUser?.id}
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
      id: 'last_login_at',
      header: 'Last Login',
      accessor: 'last_login_at',
      sortable: true,
      cell: (value) => value ? new Date(value as string).toLocaleString() : 'Never',
    },
    {
      id: 'actions',
      header: 'Actions',
      accessor: () => null,
      sortable: false,
      align: 'right',
      cell: (_, row) => (
        <div className="flex items-center gap-2 justify-end">
          {hasPermission('users:update') && (
            <button
              data-testid="edit-button"
              onClick={(e) => {
                e.stopPropagation();
                openEditModal(row);
              }}
              className="p-1 rounded hover:bg-gray-700 transition-colors"
              title="Edit user"
            >
              <Edit className="w-4 h-4 text-blue-400" />
            </button>
          )}
          {hasPermission('users:delete') && row.id !== currentUser?.id && (
            <button
              data-testid="delete-button"
              onClick={(e) => {
                e.stopPropagation();
                openDeleteModal(row);
              }}
              className="p-1 rounded hover:bg-gray-700 transition-colors"
              title="Delete user"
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
          <h1 className="text-2xl font-bold text-white">User Management</h1>
          <p className="text-gray-400 mt-1">Manage user accounts, roles, and permissions</p>
        </div>
        {hasPermission('users:create') && (
          <button
            onClick={openCreateModal}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
          >
            <Plus className="w-5 h-5" />
            Create User
          </button>
        )}
      </div>

      {/* Search and Filters */}
      <div className="flex items-center gap-4">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
          <input
            type="text"
            placeholder="Search by username or email..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-10 pr-4 py-2 bg-gray-800 border border-gray-700 rounded-lg text-white placeholder:text-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>
        <button
          className="flex items-center gap-2 px-4 py-2 bg-gray-800 border border-gray-700 hover:bg-gray-700 text-white rounded-lg transition-colors"
          title="Advanced filters (coming soon)"
        >
          <Filter className="w-5 h-5" />
          Filters
        </button>
      </div>

      {/* Users Table */}
      <div className="bg-gray-900 rounded-lg border border-gray-800 overflow-hidden">
        <DataTable
          data={users}
          columns={columns}
          loading={loading}
          height={600}
          sortState={sortState}
          onSortChange={setSortState}
          emptyMessage="No users found"
        />
      </div>

      {/* Pagination */}
      <div className="flex items-center justify-between text-sm text-gray-400">
        <span>
          Showing {users.length} of {totalUsers} users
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
            disabled={users.length < pageSize}
            className="px-3 py-1 bg-gray-800 border border-gray-700 rounded hover:bg-gray-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Next
          </button>
        </div>
      </div>

      {/* Create User Modal */}
      <Modal
        open={showCreateModal}
        onClose={() => setShowCreateModal(false)}
        title="Create User"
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
            label="Username"
            value={formData.username}
            onChange={(e) => setFormData({ ...formData, username: e.target.value })}
            error={formErrors.username}
            required
            placeholder="johndoe"
          />
          <TextInput
            label="Email"
            type="email"
            value={formData.email}
            onChange={(e) => setFormData({ ...formData, email: e.target.value })}
            error={formErrors.email}
            required
            placeholder="john@example.com"
          />
          <div className="grid grid-cols-2 gap-4">
            <TextInput
              label="Full Name"
              value={formData.full_name}
              onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
              error={formErrors.full_name}
              placeholder="John Doe"
            />
            <TextInput
              label="Phone"
              value={formData.phone}
              onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
              error={formErrors.phone}
              placeholder="+1234567890"
            />
          </div>
          <PasswordInput
            label="Password"
            value={formData.password}
            onChange={(e) => setFormData({ ...formData, password: e.target.value })}
            error={formErrors.password}
            required
            placeholder="Min 8 characters"
          />
          {formData.password && (
            <PasswordStrength password={formData.password} showRequirements />
          )}
          <PasswordInput
            label="Confirm Password"
            value={formData.confirm_password}
            onChange={(e) => setFormData({ ...formData, confirm_password: e.target.value })}
            error={formErrors.confirm_password}
            required
            placeholder="Re-enter password"
          />
          <Select
            label="Organization"
            value={formData.organization_id}
            onChange={(e) => setFormData({ ...formData, organization_id: e.target.value })}
            options={orgOptions}
            error={formErrors.organization_id}
            required
            placeholder="Select organization"
          />
          <MultiSelect
            label="Roles"
            value={formData.role_ids}
            onChange={(values) => setFormData({ ...formData, role_ids: values as number[] })}
            options={roleOptions}
            error={formErrors.role_ids}
            required
            placeholder="Select roles"
          />
        </div>
      </Modal>

      {/* Edit User Modal */}
      <Modal
        open={showEditModal}
        onClose={() => setShowEditModal(false)}
        title="Edit User"
        size="lg"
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
            label="Username"
            value={formData.username}
            disabled
            helperText="Username cannot be changed"
          />
          <TextInput
            label="Email"
            type="email"
            value={formData.email}
            onChange={(e) => setFormData({ ...formData, email: e.target.value })}
            error={formErrors.email}
            required
            placeholder="john@example.com"
          />
          <div className="grid grid-cols-2 gap-4">
            <TextInput
              label="Full Name"
              value={formData.full_name}
              onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
              error={formErrors.full_name}
              placeholder="John Doe"
            />
            <TextInput
              label="Phone"
              value={formData.phone}
              onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
              error={formErrors.phone}
              placeholder="+1234567890"
            />
          </div>
          <MultiSelect
            label="Roles"
            value={formData.role_ids}
            onChange={(values) => setFormData({ ...formData, role_ids: values as number[] })}
            options={roleOptions}
            error={formErrors.role_ids}
            required
            placeholder="Select roles"
          />
        </div>
      </Modal>

      {/* Delete Confirmation Modal */}
      <Modal
        open={showDeleteModal}
        onClose={() => setShowDeleteModal(false)}
        title="Delete User"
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
            Are you sure you want to delete user <strong>{selectedUser?.username}</strong>?
          </p>
          <p className="text-sm text-red-400">
            This action cannot be undone. The user will lose access immediately.
          </p>
          {selectedUser && (
            <div className="p-4 bg-gray-800 rounded-lg space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-400">Username:</span>
                <span className="text-white">{selectedUser.username}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Email:</span>
                <span className="text-white">{selectedUser.email}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Roles:</span>
                <span className="text-white">{selectedUser.roles?.map(r => r.name).join(', ')}</span>
              </div>
            </div>
          )}
        </div>
      </Modal>
    </div>
  );
}

export default UsersPage;
