/**
 * UsersPage - User Management Interface
 *
 * Electric Control Room v3.0 Design System
 *
 * Features:
 * - User list table with pagination and search
 * - Create/edit user modals with glassmorphism
 * - Delete confirmation
 * - Activate/deactivate toggle
 * - Role assignment
 * - Sci-fi visual effects and animations
 */

import { useState, useEffect, useCallback, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Plus,
  Edit,
  Trash2,
  Search,
  Filter,
  Users,
  Shield,
  UserCheck,
  UserX,
  Zap,
  Activity,
  Clock,
  Mail,
  Phone,
  Building2,
  ChevronLeft,
  ChevronRight,
  X
} from 'lucide-react';
import { userApi } from '../../api/userApi';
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
import { AnimatedGrid, ScanLine, DataStream } from '../../components/effects';

// ============================================
// Animation Variants
// ============================================

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.1,
      delayChildren: 0.2,
    },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: {
    opacity: 1,
    y: 0,
    transition: {
      type: 'spring',
      stiffness: 100,
      damping: 15,
    },
  },
};

const cardVariants = {
  hidden: { opacity: 0, scale: 0.95 },
  visible: {
    opacity: 1,
    scale: 1,
    transition: {
      type: 'spring',
      stiffness: 100,
      damping: 15,
    },
  },
};

const tableRowVariants = {
  hidden: { opacity: 0, x: -20 },
  visible: (index: number) => ({
    opacity: 1,
    x: 0,
    transition: {
      delay: index * 0.05,
      type: 'spring',
      stiffness: 100,
      damping: 15,
    },
  }),
  hover: {
    scale: 1.002,
    boxShadow: '0 0 20px rgba(0, 240, 255, 0.15)',
    transition: { duration: 0.2 },
  },
};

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
// Sub-components
// ============================================

// Glowing Avatar Component
function GlowingAvatar({
  user,
  size = 'md'
}: {
  user: User;
  size?: 'sm' | 'md' | 'lg';
}) {
  const sizeClasses = {
    sm: 'w-8 h-8 text-sm',
    md: 'w-10 h-10 text-base',
    lg: 'w-12 h-12 text-lg',
  };

  const isActive = user.is_active;
  const borderColor = isActive ? 'border-green-400' : 'border-gray-600';
  const glowColor = isActive ? 'shadow-green-400/30' : 'shadow-gray-600/30';

  return (
    <motion.div
      className={`
        ${sizeClasses[size]} rounded-full flex items-center justify-center
        border-2 ${borderColor} shadow-lg ${glowColor}
        bg-gradient-to-br from-grid-surface to-grid-panel
        font-semibold text-grid-accent
        transition-all duration-300
      `}
      whileHover={{
        scale: 1.1,
        boxShadow: isActive
          ? '0 0 20px rgba(34, 197, 94, 0.5)'
          : '0 0 20px rgba(107, 114, 128, 0.5)',
      }}
    >
      {user.avatar_url ? (
        <img
          src={user.avatar_url}
          alt={user.username}
          className="w-full h-full rounded-full object-cover"
        />
      ) : (
        user.username.charAt(0).toUpperCase()
      )}
    </motion.div>
  );
}

// Status Badge Component
function StatusBadge({
  isActive,
  onClick,
  disabled
}: {
  isActive: boolean;
  onClick?: () => void;
  disabled?: boolean;
}) {
  return (
    <motion.button
      onClick={onClick}
      disabled={disabled}
      className={`
        relative px-3 py-1.5 rounded-full text-xs font-semibold
        border transition-all duration-300
        ${isActive
          ? 'bg-green-500/10 border-green-500/50 text-green-400'
          : 'bg-red-500/10 border-red-500/50 text-red-400'
        }
        ${!disabled ? 'hover:scale-105 cursor-pointer' : 'opacity-60 cursor-not-allowed'}
      `}
      whileHover={!disabled ? {
        boxShadow: isActive
          ? '0 0 15px rgba(34, 197, 94, 0.4)'
          : '0 0 15px rgba(239, 68, 68, 0.4)',
      } : {}}
      whileTap={!disabled ? { scale: 0.95 } : {}}
    >
      <span className="flex items-center gap-1.5">
        {isActive ? (
          <>
            <motion.span
              className="w-1.5 h-1.5 rounded-full bg-green-400"
              animate={{ opacity: [1, 0.5, 1] }}
              transition={{ duration: 2, repeat: Infinity }}
            />
            Active
          </>
        ) : (
          <>
            <span className="w-1.5 h-1.5 rounded-full bg-red-400" />
            Inactive
          </>
        )}
      </span>
    </motion.button>
  );
}

// Role Tag Component
function RoleTag({ role }: { role: Role }) {
  const roleColors: Record<string, string> = {
    admin: 'from-purple-500/20 to-purple-600/10 border-purple-500/50 text-purple-300',
    operator: 'from-blue-500/20 to-blue-600/10 border-blue-500/50 text-blue-300',
    viewer: 'from-gray-500/20 to-gray-600/10 border-gray-500/50 text-gray-300',
    default: 'from-cyan-500/20 to-cyan-600/10 border-cyan-500/50 text-cyan-300',
  };

  const colorClass = roleColors[role.name.toLowerCase()] || roleColors.default;

  return (
    <motion.span
      className={`
        inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-xs font-medium
        bg-gradient-to-r border backdrop-blur-sm
        ${colorClass}
      `}
      initial={{ opacity: 0, scale: 0.8 }}
      animate={{ opacity: 1, scale: 1 }}
      whileHover={{ scale: 1.05 }}
    >
      <Shield className="w-3 h-3" />
      {role.name}
    </motion.span>
  );
}

// Action Button Component
function ActionButton({
  icon: Icon,
  onClick,
  variant = 'default',
  title,
  disabled
}: {
  icon: typeof Edit;
  onClick: () => void;
  variant?: 'default' | 'danger';
  title?: string;
  disabled?: boolean;
}) {
  const variantClasses = {
    default: 'text-cyan-400 hover:bg-cyan-500/20 hover:shadow-cyan-500/30',
    danger: 'text-red-400 hover:bg-red-500/20 hover:shadow-red-500/30',
  };

  return (
    <motion.button
      onClick={onClick}
      disabled={disabled}
      title={title}
      className={`
        p-2 rounded-lg border border-transparent
        transition-all duration-300
        ${variantClasses[variant]}
        hover:border-current hover:shadow-lg
        disabled:opacity-50 disabled:cursor-not-allowed
      `}
      whileHover={!disabled ? { scale: 1.1 } : {}}
      whileTap={!disabled ? { scale: 0.9 } : {}}
    >
      <Icon className="w-4 h-4" />
    </motion.button>
  );
}

// Stats Card Component
function StatsCard({
  icon: Icon,
  label,
  value,
  color,
  delay = 0
}: {
  icon: typeof Users;
  label: string;
  value: number | string;
  color: string;
  delay?: number;
}) {
  return (
    <motion.div
      variants={cardVariants}
      initial="hidden"
      animate="visible"
      transition={{ delay }}
      className={`
        relative p-4 rounded-xl border border-grid-border/50
        bg-gradient-to-br from-grid-surface/80 to-grid-panel/50
        backdrop-blur-sm overflow-hidden group
      `}
    >
      {/* Background glow */}
      <div
        className={`
          absolute inset-0 opacity-0 group-hover:opacity-100
          transition-opacity duration-500
          ${color}
        `}
        style={{ filter: 'blur(40px)' }}
      />

      <div className="relative flex items-center gap-3">
        <div className={`p-2 rounded-lg bg-grid-panel/50 ${color.replace('bg-', 'text-').replace('/10', '')}`}>
          <Icon className="w-5 h-5" />
        </div>
        <div>
          <p className="text-xs text-grid-muted uppercase tracking-wider">{label}</p>
          <p className="text-xl font-bold text-white">{value}</p>
        </div>
      </div>
    </motion.div>
  );
}

// Glassmorphism Modal Content
function GlassModalContent({ children }: { children: React.ReactNode }) {
  return (
    <div className="relative">
      {/* Animated border */}
      <motion.div
        className="absolute -inset-px rounded-lg bg-gradient-to-r from-cyan-500/50 via-purple-500/50 to-cyan-500/50"
        animate={{
          backgroundPosition: ['0% 50%', '100% 50%', '0% 50%'],
        }}
        transition={{
          duration: 5,
          repeat: Infinity,
          ease: 'linear',
        }}
        style={{ backgroundSize: '200% 200%' }}
      />
      <div className="relative bg-grid-panel/90 backdrop-blur-xl rounded-lg p-1">
        {children}
      </div>
    </div>
  );
}

// Form Field with Grid Style
function GridFormField({
  label,
  children,
  required,
  error
}: {
  label: string;
  children: React.ReactNode;
  required?: boolean;
  error?: string;
}) {
  return (
    <motion.div
      className="space-y-2"
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
    >
      <label className="flex items-center gap-2 text-sm font-medium text-grid-text">
        <Zap className="w-3 h-3 text-cyan-400" />
        {label}
        {required && <span className="text-red-400">*</span>}
      </label>
      {children}
      {error && (
        <motion.p
          initial={{ opacity: 0, x: -10 }}
          animate={{ opacity: 1, x: 0 }}
          className="text-xs text-red-400 flex items-center gap-1"
        >
          <X className="w-3 h-3" />
          {error}
        </motion.p>
      )}
    </motion.div>
  );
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
  const [searchFocused, setSearchFocused] = useState(false);
  const [statusFilter, setStatusFilter] = useState<'all' | 'active' | 'inactive'>('all');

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
  // Computed Stats
  // ============================================

  const stats = useMemo(() => {
    const activeUsers = users.filter(u => u.is_active).length;
    const inactiveUsers = users.filter(u => !u.is_active).length;
    return {
      total: totalUsers,
      active: activeUsers,
      inactive: inactiveUsers,
    };
  }, [users, totalUsers]);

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

  // Filter users by status
  const filteredUsers = useMemo(() => {
    if (statusFilter === 'all') return users;
    return users.filter(u => statusFilter === 'active' ? u.is_active : !u.is_active);
  }, [users, statusFilter]);

  const columns: ColumnDef<User>[] = [
    {
      id: 'username',
      header: 'User',
      accessor: 'username',
      sortable: true,
      cell: (value, row) => (
        <div className="flex items-center gap-3">
          <GlowingAvatar user={row} size="md" />
          <div>
            <p className="font-medium text-white">{String(value)}</p>
            <p className="text-xs text-grid-muted">{row.email}</p>
          </div>
        </div>
      ),
    },
    {
      id: 'full_name',
      header: 'Full Name',
      accessor: 'full_name',
      cell: (value) => (
        <span className="text-grid-text">
          {(value as string | null) || <span className="text-grid-muted">-</span>}
        </span>
      ),
    },
    {
      id: 'roles',
      header: 'Roles',
      accessor: (row) => row.roles?.map(r => r.name).join(', ') || '-',
      cell: (_, row) => (
        <div className="flex flex-wrap gap-1">
          {row.roles?.map(role => (
            <RoleTag key={role.id} role={role} />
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
        <StatusBadge
          isActive={value as boolean}
          onClick={() => handleToggleStatus(row)}
          disabled={!hasPermission('users:update') || row.id === currentUser?.id}
        />
      ),
    },
    {
      id: 'last_login_at',
      header: 'Last Login',
      accessor: 'last_login_at',
      sortable: true,
      cell: (value) => (
        <div className="flex items-center gap-2 text-grid-muted">
          <Clock className="w-4 h-4" />
          <span>{value ? new Date(value as string).toLocaleString() : 'Never'}</span>
        </div>
      ),
    },
    {
      id: 'actions',
      header: 'Actions',
      accessor: () => null,
      sortable: false,
      align: 'right',
      cell: (_, row) => (
        <div className="flex items-center gap-1 justify-end">
          {hasPermission('users:update') && (
            <ActionButton
              icon={Edit}
              onClick={() => openEditModal(row)}
              title="Edit user"
            />
          )}
          {hasPermission('users:delete') && row.id !== currentUser?.id && (
            <ActionButton
              icon={Trash2}
              onClick={() => openDeleteModal(row)}
              variant="danger"
              title="Delete user"
            />
          )}
        </div>
      ),
    },
  ];

  // ============================================
  // Render
  // ============================================

  return (
    <motion.div
      className="relative min-h-screen p-6 space-y-6 overflow-hidden"
      variants={containerVariants}
      initial="hidden"
      animate="visible"
    >
      {/* Background Effects */}
      <AnimatedGrid opacity={0.02} />
      <ScanLine speed={12} />
      <DataStream count={6} />

      {/* Toast Notification */}
      <AnimatePresence>
        {toast && (
          <motion.div
            initial={{ opacity: 0, y: -50, x: '-50%' }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -50 }}
            className={`
              fixed top-4 left-1/2 -translate-x-1/2 z-50 px-6 py-3 rounded-xl
              border backdrop-blur-xl shadow-2xl
              ${toast.type === 'success'
                ? 'bg-green-500/10 border-green-500/50 text-green-400'
                : 'bg-red-500/10 border-red-500/50 text-red-400'
              }
            `}
          >
            <div className="flex items-center gap-2">
              {toast.type === 'success' ? (
                <UserCheck className="w-5 h-5" />
              ) : (
                <UserX className="w-5 h-5" />
              )}
              <span className="font-medium">{toast.message}</span>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Header */}
      <motion.div
        variants={itemVariants}
        className="flex items-center justify-between"
      >
        <div className="space-y-1">
          <div className="flex items-center gap-3">
            <motion.div
              className="p-3 rounded-xl bg-gradient-to-br from-cyan-500/20 to-purple-500/20 border border-cyan-500/30"
              animate={{
                boxShadow: [
                  '0 0 20px rgba(0, 240, 255, 0.2)',
                  '0 0 40px rgba(0, 240, 255, 0.4)',
                  '0 0 20px rgba(0, 240, 255, 0.2)',
                ],
              }}
              transition={{ duration: 3, repeat: Infinity }}
            >
              <Users className="w-6 h-6 text-cyan-400" />
            </motion.div>
            <div>
              <h1 className="text-2xl font-bold text-white tracking-tight">
                User Management
              </h1>
              <p className="text-grid-muted">
                Manage user accounts, roles, and permissions
              </p>
            </div>
          </div>
        </div>

        {hasPermission('users:create') && (
          <motion.button
            onClick={openCreateModal}
            className={`
              flex items-center gap-2 px-5 py-2.5 rounded-xl
              bg-gradient-to-r from-cyan-500 to-blue-600
              text-white font-semibold
              border border-cyan-400/30
              shadow-lg shadow-cyan-500/25
              transition-all duration-300
            `}
            whileHover={{
              scale: 1.05,
              boxShadow: '0 0 30px rgba(0, 240, 255, 0.5)',
            }}
            whileTap={{ scale: 0.95 }}
          >
            <Plus className="w-5 h-5" />
            <span>Create User</span>
          </motion.button>
        )}
      </motion.div>

      {/* Stats Cards */}
      <motion.div
        variants={itemVariants}
        className="grid grid-cols-1 md:grid-cols-3 gap-4"
      >
        <StatsCard
          icon={Users}
          label="Total Users"
          value={stats.total}
          color="bg-cyan-500/10"
          delay={0}
        />
        <StatsCard
          icon={UserCheck}
          label="Active Users"
          value={stats.active}
          color="bg-green-500/10"
          delay={0.1}
        />
        <StatsCard
          icon={UserX}
          label="Inactive Users"
          value={stats.inactive}
          color="bg-red-500/10"
          delay={0.2}
        />
      </motion.div>

      {/* Search and Filters */}
      <motion.div
        variants={itemVariants}
        className="flex items-center gap-4"
      >
        {/* Search Input with Glow Effect */}
        <div className="flex-1 relative">
          <motion.div
            className={`
              absolute -inset-0.5 rounded-xl
              bg-gradient-to-r from-cyan-500/50 to-purple-500/50
              transition-opacity duration-300
              ${searchFocused ? 'opacity-100' : 'opacity-0'}
            `}
            animate={searchFocused ? {
              opacity: [0.5, 1, 0.5],
            } : {}}
            transition={{ duration: 2, repeat: Infinity }}
          />
          <div className="relative flex items-center">
            <Search className={`
              absolute left-4 w-5 h-5 transition-colors duration-300
              ${searchFocused ? 'text-cyan-400' : 'text-grid-muted'}
            `} />
            <input
              type="text"
              placeholder="Search by username or email..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onFocus={() => setSearchFocused(true)}
              onBlur={() => setSearchFocused(false)}
              className={`
                w-full pl-12 pr-4 py-3 rounded-xl
                bg-grid-surface/80 backdrop-blur-sm
                border border-grid-border/50
                text-white placeholder:text-grid-muted
                focus:outline-none focus:border-cyan-500/50
                transition-all duration-300
              `}
            />
            {searchQuery && (
              <motion.button
                initial={{ opacity: 0, scale: 0.8 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.8 }}
                onClick={() => setSearchQuery('')}
                className="absolute right-4 p-1 rounded-full hover:bg-grid-panel"
              >
                <X className="w-4 h-4 text-grid-muted" />
              </motion.button>
            )}
          </div>
        </div>

        {/* Status Filter */}
        <div className="flex items-center gap-2 p-1 rounded-xl bg-grid-surface/50 border border-grid-border/50">
          {(['all', 'active', 'inactive'] as const).map((status) => (
            <motion.button
              key={status}
              onClick={() => setStatusFilter(status)}
              className={`
                px-4 py-2 rounded-lg text-sm font-medium
                transition-all duration-300
                ${statusFilter === status
                  ? 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/50'
                  : 'text-grid-muted hover:text-white hover:bg-grid-panel'
                }
              `}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
            >
              {status.charAt(0).toUpperCase() + status.slice(1)}
            </motion.button>
          ))}
        </div>

        {/* Filter Button */}
        <motion.button
          className={`
            flex items-center gap-2 px-4 py-3 rounded-xl
            bg-grid-surface/50 border border-grid-border/50
            text-grid-muted hover:text-white
            transition-all duration-300
          `}
          whileHover={{
            scale: 1.02,
            borderColor: 'rgba(0, 240, 255, 0.5)',
          }}
          whileTap={{ scale: 0.98 }}
          title="Advanced filters (coming soon)"
        >
          <Filter className="w-5 h-5" />
          <span>Filters</span>
        </motion.button>
      </motion.div>

      {/* Users Table */}
      <motion.div
        variants={itemVariants}
        className="relative rounded-2xl overflow-hidden"
      >
        {/* Table border glow */}
        <div className="absolute -inset-px rounded-2xl bg-gradient-to-r from-cyan-500/20 via-purple-500/20 to-cyan-500/20" />

        <div className="relative bg-grid-panel/80 backdrop-blur-xl border border-grid-border/30 rounded-2xl overflow-hidden">
          <DataTable
            data={filteredUsers}
            columns={columns}
            loading={loading}
            height={500}
            sortState={sortState}
            onSortChange={setSortState}
            emptyMessage="No users found"
          />
        </div>
      </motion.div>

      {/* Pagination */}
      <motion.div
        variants={itemVariants}
        className="flex items-center justify-between text-sm text-grid-muted"
      >
        <span className="flex items-center gap-2">
          <Activity className="w-4 h-4 text-cyan-400" />
          Showing {filteredUsers.length} of {totalUsers} users
        </span>
        <div className="flex items-center gap-2">
          <motion.button
            onClick={() => setPage(p => Math.max(1, p - 1))}
            disabled={page === 1}
            className={`
              flex items-center gap-1 px-4 py-2 rounded-lg
              bg-grid-surface/50 border border-grid-border/50
              hover:border-cyan-500/50 hover:text-cyan-400
              disabled:opacity-50 disabled:cursor-not-allowed
              transition-all duration-300
            `}
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
          >
            <ChevronLeft className="w-4 h-4" />
            Previous
          </motion.button>
          <span className="px-4 py-2 rounded-lg bg-cyan-500/10 border border-cyan-500/30 text-cyan-400 font-medium">
            Page {page}
          </span>
          <motion.button
            onClick={() => setPage(p => p + 1)}
            disabled={users.length < pageSize}
            className={`
              flex items-center gap-1 px-4 py-2 rounded-lg
              bg-grid-surface/50 border border-grid-border/50
              hover:border-cyan-500/50 hover:text-cyan-400
              disabled:opacity-50 disabled:cursor-not-allowed
              transition-all duration-300
            `}
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
          >
            Next
            <ChevronRight className="w-4 h-4" />
          </motion.button>
        </div>
      </motion.div>

      {/* Create User Modal */}
      <AnimatePresence>
        {showCreateModal && (
          <Modal
            open={showCreateModal}
            onClose={() => setShowCreateModal(false)}
            title={
              <div className="flex items-center gap-3">
                <motion.div
                  className="p-2 rounded-lg bg-cyan-500/20"
                  animate={{
                    boxShadow: [
                      '0 0 10px rgba(0, 240, 255, 0.3)',
                      '0 0 20px rgba(0, 240, 255, 0.5)',
                      '0 0 10px rgba(0, 240, 255, 0.3)',
                    ],
                  }}
                  transition={{ duration: 2, repeat: Infinity }}
                >
                  <Users className="w-5 h-5 text-cyan-400" />
                </motion.div>
                <span>Create New User</span>
              </div>
            }
            size="lg"
            footer={
              <>
                <ModalCancelButton onClick={() => setShowCreateModal(false)} />
                <motion.button
                  onClick={handleCreate}
                  disabled={formLoading}
                  className={`
                    px-6 py-2.5 rounded-xl font-semibold
                    bg-gradient-to-r from-cyan-500 to-blue-600
                    text-white border border-cyan-400/30
                    shadow-lg shadow-cyan-500/25
                    disabled:opacity-50 disabled:cursor-not-allowed
                    transition-all duration-300
                  `}
                  whileHover={{
                    scale: 1.02,
                    boxShadow: '0 0 30px rgba(0, 240, 255, 0.5)',
                  }}
                  whileTap={{ scale: 0.98 }}
                >
                  {formLoading ? (
                    <span className="flex items-center gap-2">
                      <motion.span
                        className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full"
                        animate={{ rotate: 360 }}
                        transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
                      />
                      Creating...
                    </span>
                  ) : (
                    <span className="flex items-center gap-2">
                      <Zap className="w-4 h-4" />
                      Create User
                    </span>
                  )}
                </motion.button>
              </>
            }
          >
            <motion.div
              className="space-y-5"
              initial="hidden"
              animate="visible"
              variants={containerVariants}
            >
              <motion.div variants={itemVariants}>
                <TextInput
                  label="Username"
                  value={formData.username}
                  onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                  error={formErrors.username}
                  required
                  placeholder="johndoe"
                  icon={<Users className="w-4 h-4" />}
                />
              </motion.div>

              <motion.div variants={itemVariants}>
                <TextInput
                  label="Email"
                  type="email"
                  value={formData.email}
                  onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                  error={formErrors.email}
                  required
                  placeholder="john@example.com"
                  icon={<Mail className="w-4 h-4" />}
                />
              </motion.div>

              <motion.div variants={itemVariants} className="grid grid-cols-2 gap-4">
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
                  icon={<Phone className="w-4 h-4" />}
                />
              </motion.div>

              <motion.div variants={itemVariants}>
                <PasswordInput
                  label="Password"
                  value={formData.password}
                  onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                  error={formErrors.password}
                  required
                  placeholder="Min 8 characters"
                />
              </motion.div>

              {formData.password && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                >
                  <PasswordStrength password={formData.password} showRequirements />
                </motion.div>
              )}

              <motion.div variants={itemVariants}>
                <PasswordInput
                  label="Confirm Password"
                  value={formData.confirm_password}
                  onChange={(e) => setFormData({ ...formData, confirm_password: e.target.value })}
                  error={formErrors.confirm_password}
                  required
                  placeholder="Re-enter password"
                />
              </motion.div>

              <motion.div variants={itemVariants}>
                <Select
                  label="Organization"
                  value={formData.organization_id}
                  onChange={(e) => setFormData({ ...formData, organization_id: e.target.value })}
                  options={orgOptions}
                  error={formErrors.organization_id}
                  required
                  placeholder="Select organization"
                />
              </motion.div>

              <motion.div variants={itemVariants}>
                <MultiSelect
                  label="Roles"
                  value={formData.role_ids}
                  onChange={(values) => setFormData({ ...formData, role_ids: values as number[] })}
                  options={roleOptions}
                  error={formErrors.role_ids}
                  required
                  placeholder="Select roles"
                />
              </motion.div>
            </motion.div>
          </Modal>
        )}
      </AnimatePresence>

      {/* Edit User Modal */}
      <AnimatePresence>
        {showEditModal && (
          <Modal
            open={showEditModal}
            onClose={() => setShowEditModal(false)}
            title={
              <div className="flex items-center gap-3">
                <motion.div
                  className="p-2 rounded-lg bg-blue-500/20"
                  animate={{
                    boxShadow: [
                      '0 0 10px rgba(59, 130, 246, 0.3)',
                      '0 0 20px rgba(59, 130, 246, 0.5)',
                      '0 0 10px rgba(59, 130, 246, 0.3)',
                    ],
                  }}
                  transition={{ duration: 2, repeat: Infinity }}
                >
                  <Edit className="w-5 h-5 text-blue-400" />
                </motion.div>
                <span>Edit User</span>
              </div>
            }
            size="lg"
            footer={
              <>
                <ModalCancelButton onClick={() => setShowEditModal(false)} />
                <motion.button
                  onClick={handleUpdate}
                  disabled={formLoading}
                  className={`
                    px-6 py-2.5 rounded-xl font-semibold
                    bg-gradient-to-r from-blue-500 to-purple-600
                    text-white border border-blue-400/30
                    shadow-lg shadow-blue-500/25
                    disabled:opacity-50 disabled:cursor-not-allowed
                    transition-all duration-300
                  `}
                  whileHover={{
                    scale: 1.02,
                    boxShadow: '0 0 30px rgba(59, 130, 246, 0.5)',
                  }}
                  whileTap={{ scale: 0.98 }}
                >
                  {formLoading ? (
                    <span className="flex items-center gap-2">
                      <motion.span
                        className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full"
                        animate={{ rotate: 360 }}
                        transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
                      />
                      Updating...
                    </span>
                  ) : (
                    <span className="flex items-center gap-2">
                      <Zap className="w-4 h-4" />
                      Update User
                    </span>
                  )}
                </motion.button>
              </>
            }
          >
            <motion.div
              className="space-y-5"
              initial="hidden"
              animate="visible"
              variants={containerVariants}
            >
              <motion.div variants={itemVariants}>
                <TextInput
                  label="Username"
                  value={formData.username}
                  disabled
                  helperText="Username cannot be changed"
                  icon={<Users className="w-4 h-4" />}
                />
              </motion.div>

              <motion.div variants={itemVariants}>
                <TextInput
                  label="Email"
                  type="email"
                  value={formData.email}
                  onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                  error={formErrors.email}
                  required
                  placeholder="john@example.com"
                  icon={<Mail className="w-4 h-4" />}
                />
              </motion.div>

              <motion.div variants={itemVariants} className="grid grid-cols-2 gap-4">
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
                  icon={<Phone className="w-4 h-4" />}
                />
              </motion.div>

              <motion.div variants={itemVariants}>
                <MultiSelect
                  label="Roles"
                  value={formData.role_ids}
                  onChange={(values) => setFormData({ ...formData, role_ids: values as number[] })}
                  options={roleOptions}
                  error={formErrors.role_ids}
                  required
                  placeholder="Select roles"
                />
              </motion.div>
            </motion.div>
          </Modal>
        )}
      </AnimatePresence>

      {/* Delete Confirmation Modal */}
      <AnimatePresence>
        {showDeleteModal && (
          <Modal
            open={showDeleteModal}
            onClose={() => setShowDeleteModal(false)}
            title={
              <div className="flex items-center gap-3">
                <motion.div
                  className="p-2 rounded-lg bg-red-500/20"
                  animate={{
                    boxShadow: [
                      '0 0 10px rgba(239, 68, 68, 0.3)',
                      '0 0 20px rgba(239, 68, 68, 0.5)',
                      '0 0 10px rgba(239, 68, 68, 0.3)',
                    ],
                  }}
                  transition={{ duration: 2, repeat: Infinity }}
                >
                  <Trash2 className="w-5 h-5 text-red-400" />
                </motion.div>
                <span>Delete User</span>
              </div>
            }
            size="sm"
            footer={
              <>
                <ModalCancelButton onClick={() => setShowDeleteModal(false)} />
                <motion.button
                  onClick={handleDelete}
                  disabled={formLoading}
                  className={`
                    px-6 py-2.5 rounded-xl font-semibold
                    bg-gradient-to-r from-red-500 to-red-600
                    text-white border border-red-400/30
                    shadow-lg shadow-red-500/25
                    disabled:opacity-50 disabled:cursor-not-allowed
                    transition-all duration-300
                  `}
                  whileHover={{
                    scale: 1.02,
                    boxShadow: '0 0 30px rgba(239, 68, 68, 0.5)',
                  }}
                  whileTap={{ scale: 0.98 }}
                >
                  {formLoading ? (
                    <span className="flex items-center gap-2">
                      <motion.span
                        className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full"
                        animate={{ rotate: 360 }}
                        transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
                      />
                      Deleting...
                    </span>
                  ) : (
                    <span className="flex items-center gap-2">
                      <Trash2 className="w-4 h-4" />
                      Delete User
                    </span>
                  )}
                </motion.button>
              </>
            }
          >
            <motion.div
              className="space-y-4"
              initial="hidden"
              animate="visible"
              variants={containerVariants}
            >
              <motion.p variants={itemVariants} className="text-grid-text">
                Are you sure you want to delete user <strong className="text-white">{selectedUser?.username}</strong>?
              </motion.p>

              <motion.div
                variants={itemVariants}
                className="p-3 rounded-lg bg-red-500/10 border border-red-500/30"
              >
                <p className="text-sm text-red-400 flex items-center gap-2">
                  <UserX className="w-4 h-4" />
                  This action cannot be undone. The user will lose access immediately.
                </p>
              </motion.div>

              {selectedUser && (
                <motion.div
                  variants={itemVariants}
                  className="p-4 rounded-xl bg-grid-surface/50 border border-grid-border/50 space-y-3"
                >
                  <div className="flex items-center gap-3">
                    <GlowingAvatar user={selectedUser} size="lg" />
                    <div>
                      <p className="font-semibold text-white">{selectedUser.username}</p>
                      <p className="text-sm text-grid-muted">{selectedUser.email}</p>
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2 pt-2 border-t border-grid-border/30">
                    {selectedUser.roles?.map(role => (
                      <RoleTag key={role.id} role={role} />
                    ))}
                  </div>
                </motion.div>
              )}
            </motion.div>
          </Modal>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

export default UsersPage;
