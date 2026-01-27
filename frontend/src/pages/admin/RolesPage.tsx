/**
 * RolesPage - Role Management Interface
 *
 * Sci-Fi Styled Role Permission Management
 * Design System: Electric Control Room v3.0
 *
 * Features:
 * - Role cards with panel-elevated design
 * - Glowing permission count badges
 * - Permission matrix with grid-accent checkboxes
 * - Glass morphism modals with animations
 * - Framer Motion entrance animations
 */

import { useState, useEffect, useCallback, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Plus,
  Edit,
  Trash2,
  Lock,
  Shield,
  ShieldCheck,
  Users,
  Key,
  Sparkles,
  ChevronRight,
  Search,
  CheckSquare,
  Square,
  MinusSquare,
  Save,
  AlertTriangle,
  Check,
} from 'lucide-react';
import { roleApi } from '../../api/roleApi';
import type { Role, RoleCreate, RoleUpdate, Permission } from '../../types/auth';
import { DataTable, ColumnDef, SortState } from '../../components/ui/DataTable';
import { Modal, ModalCancelButton, ModalConfirmButton } from '../../components/ui/Modal';
import { TextInput, Textarea, Checkbox } from '../../components/ui/FormInput';
import { useAuthStore } from '../../stores/authStore';
import { formatApiError } from '../../utils/errorHandler';
import { AnimatedGrid, ScanLine, EnergyParticles } from '../../components/effects';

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

interface PermissionGroup {
  resource: string;
  permissions: Permission[];
}

// ============================================
// Animation Variants
// ============================================

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.08,
      delayChildren: 0.1,
    },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 20, scale: 0.95 },
  visible: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: {
      type: 'spring',
      stiffness: 300,
      damping: 24,
    },
  },
};

const pulseVariants = {
  pulse: {
    scale: [1, 1.05, 1],
    opacity: [0.7, 1, 0.7],
    transition: {
      duration: 2,
      repeat: Infinity,
      ease: 'easeInOut',
    },
  },
};

const checkboxVariants = {
  unchecked: { scale: 1 },
  checked: {
    scale: [1, 1.2, 1],
    transition: { duration: 0.2 },
  },
};

// ============================================
// Sub-Components
// ============================================

/**
 * Glowing Badge Component
 */
interface GlowBadgeProps {
  count: number;
  label: string;
  color: 'accent' | 'success' | 'warning' | 'purple';
}

function GlowBadge({ count, label, color }: GlowBadgeProps) {
  const colorClasses = {
    accent: 'text-grid-accent bg-grid-accent/15 border-grid-accent/30 shadow-[0_0_15px_rgba(0,240,255,0.3)]',
    success: 'text-grid-success bg-grid-success/15 border-grid-success/30 shadow-[0_0_15px_rgba(0,255,145,0.3)]',
    warning: 'text-grid-warning bg-grid-warning/15 border-grid-warning/30 shadow-[0_0_15px_rgba(255,200,0,0.3)]',
    purple: 'text-purple-400 bg-purple-500/15 border-purple-500/30 shadow-[0_0_15px_rgba(167,139,250,0.3)]',
  };

  return (
    <motion.span
      className={`
        inline-flex items-center gap-1.5 px-3 py-1
        text-xs font-bold uppercase tracking-wider
        font-mono rounded-lg border
        ${colorClasses[color]}
      `}
      animate={pulseVariants.pulse}
    >
      <span className="text-sm font-display">{count}</span>
      <span className="opacity-80">{label}</span>
    </motion.span>
  );
}

/**
 * Role Card Component
 */
interface RoleCardProps {
  role: Role;
  index: number;
  onEdit: () => void;
  onEditPermissions: () => void;
  onDelete: () => void;
  canUpdate: boolean;
  canDelete: boolean;
}

function RoleCard({
  role,
  index,
  onEdit,
  onEditPermissions,
  onDelete,
  canUpdate,
  canDelete,
}: RoleCardProps) {
  return (
    <motion.div
      variants={itemVariants}
      initial="rest"
      whileHover="hover"
      animate="rest"
      className="panel-elevated p-5 relative overflow-hidden group"
      style={{ animationDelay: `${index * 0.05}s` }}
    >
      {/* Background glow effect */}
      <div className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-500">
        <div className={`
          absolute -top-20 -right-20 w-40 h-40 rounded-full blur-3xl
          ${role.is_system ? 'bg-purple-500/10' : 'bg-grid-accent/10'}
        `} />
      </div>

      {/* Top accent line */}
      <motion.div
        className={`
          absolute top-0 left-0 right-0 h-0.5
          ${role.is_system
            ? 'bg-gradient-to-r from-transparent via-purple-500 to-transparent'
            : 'bg-gradient-to-r from-transparent via-grid-accent to-transparent'
          }
        `}
        initial={{ scaleX: 0 }}
        animate={{ scaleX: 1 }}
        transition={{ delay: index * 0.1, duration: 0.5 }}
      />

      <div className="relative z-10">
        {/* Header */}
        <div className="flex items-start justify-between mb-4">
          <div className="flex items-center gap-3">
            {/* Icon */}
            <motion.div
              className={`
                w-12 h-12 rounded-xl flex items-center justify-center
                border backdrop-blur-sm
                ${role.is_system
                  ? 'bg-purple-500/15 border-purple-500/30'
                  : 'bg-grid-accent/15 border-grid-accent/30'
                }
              `}
              whileHover={{ scale: 1.1, rotate: 5 }}
              transition={{ type: 'spring', stiffness: 400 }}
            >
              {role.is_system ? (
                <Lock className="w-5 h-5 text-purple-400" />
              ) : (
                <Shield className="w-5 h-5 text-grid-accent" />
              )}
            </motion.div>

            {/* Name and slug */}
            <div>
              <h3 className="font-display font-semibold text-grid-text text-lg tracking-wide">
                {role.name}
              </h3>
              <p className="text-xs text-grid-muted font-mono mt-0.5">{role.slug}</p>
            </div>
          </div>

          {/* Badges */}
          <div className="flex flex-col items-end gap-2">
            {role.is_system && (
              <span className="badge-isdp text-2xs">System</span>
            )}
            {role.is_default && (
              <span className="badge-warning text-2xs">Default</span>
            )}
          </div>
        </div>

        {/* Description */}
        {role.description && (
          <p className="text-sm text-grid-muted mb-4 line-clamp-2 font-body">
            {role.description}
          </p>
        )}

        {/* Stats */}
        <div className="flex items-center gap-4 mb-4">
          <GlowBadge
            count={role.permissions.length}
            label="perms"
            color={role.is_system ? 'purple' : 'accent'}
          />
          <div className="flex items-center gap-1.5 text-sm text-grid-muted">
            <Users className="w-4 h-4" />
            <span className="font-mono">{role.user_count || 0}</span>
            <span className="text-xs">users</span>
          </div>
        </div>

        {/* Actions */}
        <div className="flex items-center gap-2 pt-3 border-t border-grid-border/50">
          {canUpdate && (
            <>
              <motion.button
                onClick={(e) => {
                  e.stopPropagation();
                  onEditPermissions();
                }}
                className="btn-sm btn-secondary flex items-center gap-1.5 flex-1 justify-center"
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
              >
                <Key className="w-3.5 h-3.5" />
                <span>Permissions</span>
              </motion.button>
              {!role.is_system && (
                <motion.button
                  onClick={(e) => {
                    e.stopPropagation();
                    onEdit();
                  }}
                  className="p-2 rounded-lg bg-grid-panel border border-grid-border/50 hover:border-grid-accent/50 hover:bg-grid-accent/10 transition-all"
                  whileHover={{ scale: 1.1 }}
                  whileTap={{ scale: 0.95 }}
                  title="Edit role"
                >
                  <Edit className="w-4 h-4 text-grid-accent" />
                </motion.button>
              )}
            </>
          )}
          {canDelete && !role.is_system && (
            <motion.button
              onClick={(e) => {
                e.stopPropagation();
                onDelete();
              }}
              className="p-2 rounded-lg bg-grid-panel border border-grid-border/50 hover:border-grid-danger/50 hover:bg-grid-danger/10 transition-all"
              whileHover={{ scale: 1.1 }}
              whileTap={{ scale: 0.95 }}
              title="Delete role"
            >
              <Trash2 className="w-4 h-4 text-grid-danger" />
            </motion.button>
          )}
        </div>
      </div>
    </motion.div>
  );
}

/**
 * Enhanced Permission Checkbox with Sci-Fi Styling
 */
interface SciFiPermissionCheckboxProps {
  permissions: Permission[];
  selectedIds: number[];
  onChange: (selectedIds: number[]) => void;
  disabled?: boolean;
}

function SciFiPermissionCheckbox({
  permissions,
  selectedIds,
  onChange,
  disabled,
}: SciFiPermissionCheckboxProps) {
  const [searchQuery, setSearchQuery] = useState('');

  // Initialize expanded groups with all resources from permissions (lazy initialization)
  const [expandedGroups, setExpandedGroups] = useState<Set<string>>(() => {
    const resources = [...new Set(permissions.map(p => p.resource))];
    return new Set(resources);
  });

  // Track if we've initialized based on permissions prop changes
  const [hasInitialized, setHasInitialized] = useState(false);

  // Re-initialize when permissions change and we haven't initialized yet
  const resourcesKey = useMemo(() => {
    return [...new Set(permissions.map(p => p.resource))].sort().join(',');
  }, [permissions]);

  // When permissions change, expand all new groups
  useMemo(() => {
    if (!hasInitialized && permissions.length > 0) {
      const resources = [...new Set(permissions.map(p => p.resource))];
      setExpandedGroups(new Set(resources));
      setHasInitialized(true);
    }
  }, [resourcesKey, hasInitialized, permissions]);

  // Group permissions by resource
  const permissionGroups = useMemo(() => {
    const groups: Record<string, PermissionGroup> = {};

    permissions.forEach((permission) => {
      if (!groups[permission.resource]) {
        groups[permission.resource] = {
          resource: permission.resource,
          permissions: [],
        };
      }
      groups[permission.resource].permissions.push(permission);
    });

    return Object.values(groups);
  }, [permissions]);

  // Filter groups by search query
  const filteredGroups = useMemo(() => {
    if (!searchQuery) return permissionGroups;

    return permissionGroups
      .map((group) => ({
        ...group,
        permissions: group.permissions.filter((p) =>
          p.resource.toLowerCase().includes(searchQuery.toLowerCase()) ||
          p.action.toLowerCase().includes(searchQuery.toLowerCase()) ||
          (p.description && p.description.toLowerCase().includes(searchQuery.toLowerCase()))
        ),
      }))
      .filter((group) => group.permissions.length > 0);
  }, [permissionGroups, searchQuery]);

  const isSelected = (permissionId: number) => selectedIds.includes(permissionId);

  const isGroupSelected = (group: PermissionGroup) =>
    group.permissions.every((p) => isSelected(p.id));

  const isGroupIndeterminate = (group: PermissionGroup) => {
    const selectedCount = group.permissions.filter((p) => isSelected(p.id)).length;
    return selectedCount > 0 && selectedCount < group.permissions.length;
  };

  const togglePermission = (permissionId: number) => {
    if (disabled) return;
    if (isSelected(permissionId)) {
      onChange(selectedIds.filter((id) => id !== permissionId));
    } else {
      onChange([...selectedIds, permissionId]);
    }
  };

  const toggleGroup = (group: PermissionGroup) => {
    if (disabled) return;
    const groupIds = group.permissions.map((p) => p.id);

    if (isGroupSelected(group)) {
      onChange(selectedIds.filter((id) => !groupIds.includes(id)));
    } else {
      const newIds = [...selectedIds];
      groupIds.forEach((id) => {
        if (!newIds.includes(id)) {
          newIds.push(id);
        }
      });
      onChange(newIds);
    }
  };

  const toggleExpandGroup = (resource: string) => {
    const newExpanded = new Set(expandedGroups);
    if (newExpanded.has(resource)) {
      newExpanded.delete(resource);
    } else {
      newExpanded.add(resource);
    }
    setExpandedGroups(newExpanded);
  };

  const selectAll = () => {
    if (disabled) return;
    onChange(permissions.map((p) => p.id));
  };

  const clearAll = () => {
    if (disabled) return;
    onChange([]);
  };

  return (
    <div className="space-y-4">
      {/* Search and Bulk Actions */}
      <div className="flex items-center gap-3">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-grid-muted" />
          <input
            type="text"
            placeholder="Search permissions..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="input input-sm pl-10"
          />
        </div>
        <motion.button
          onClick={selectAll}
          disabled={disabled}
          className="btn-sm btn-secondary"
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
        >
          Select All
        </motion.button>
        <motion.button
          onClick={clearAll}
          disabled={disabled}
          className="btn-sm btn-ghost"
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
        >
          Clear
        </motion.button>
      </div>

      {/* Permission Groups - Matrix Style */}
      <div className="space-y-3 max-h-[400px] overflow-y-auto scrollbar-thin pr-2">
        <AnimatePresence>
          {filteredGroups.length === 0 ? (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="text-center py-8 text-grid-muted panel-inset"
            >
              <Search className="w-8 h-8 mx-auto mb-2 opacity-50" />
              <p>No permissions found</p>
            </motion.div>
          ) : (
            filteredGroups.map((group, groupIndex) => (
              <motion.div
                key={group.resource}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: groupIndex * 0.05 }}
                className="panel-inset rounded-xl overflow-hidden"
              >
                {/* Group Header */}
                <motion.button
                  onClick={() => toggleExpandGroup(group.resource)}
                  className="flex items-center justify-between w-full p-3 hover:bg-grid-panel/50 transition-colors"
                  whileTap={{ scale: 0.99 }}
                >
                  <div className="flex items-center gap-3">
                    <motion.div
                      onClick={(e) => {
                        e.stopPropagation();
                        toggleGroup(group);
                      }}
                      className="cursor-pointer"
                      variants={checkboxVariants}
                      animate={isGroupSelected(group) ? 'checked' : 'unchecked'}
                    >
                      {isGroupSelected(group) ? (
                        <CheckSquare className="w-5 h-5 text-grid-accent drop-shadow-[0_0_8px_rgba(0,240,255,0.6)]" />
                      ) : isGroupIndeterminate(group) ? (
                        <MinusSquare className="w-5 h-5 text-grid-accent/70" />
                      ) : (
                        <Square className="w-5 h-5 text-grid-muted" />
                      )}
                    </motion.div>
                    <span className="font-display font-semibold text-grid-text capitalize tracking-wide">
                      {group.resource}
                    </span>
                    <span className="text-xs text-grid-muted font-mono bg-grid-surface/50 px-2 py-0.5 rounded">
                      {group.permissions.filter((p) => isSelected(p.id)).length}/{group.permissions.length}
                    </span>
                  </div>
                  <motion.div
                    animate={{ rotate: expandedGroups.has(group.resource) ? 90 : 0 }}
                    transition={{ duration: 0.2 }}
                  >
                    <ChevronRight className="w-4 h-4 text-grid-muted" />
                  </motion.div>
                </motion.button>

                {/* Group Permissions */}
                <AnimatePresence>
                  {expandedGroups.has(group.resource) && (
                    <motion.div
                      initial={{ height: 0, opacity: 0 }}
                      animate={{ height: 'auto', opacity: 1 }}
                      exit={{ height: 0, opacity: 0 }}
                      transition={{ duration: 0.2 }}
                      className="overflow-hidden"
                    >
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-1 p-2 pt-0">
                        {group.permissions.map((permission, permIndex) => (
                          <motion.button
                            key={permission.id}
                            onClick={() => togglePermission(permission.id)}
                            disabled={disabled}
                            initial={{ opacity: 0, y: -10 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: permIndex * 0.02 }}
                            className={`
                              flex items-center gap-2 p-2.5 rounded-lg text-left
                              transition-all duration-200 group/perm
                              ${isSelected(permission.id)
                                ? 'bg-grid-accent/10 border border-grid-accent/30'
                                : 'hover:bg-grid-panel/80 border border-transparent'
                              }
                              disabled:opacity-50 disabled:cursor-not-allowed
                            `}
                          >
                            <motion.div
                              variants={checkboxVariants}
                              animate={isSelected(permission.id) ? 'checked' : 'unchecked'}
                            >
                              {isSelected(permission.id) ? (
                                <motion.div
                                  initial={{ scale: 0 }}
                                  animate={{ scale: 1 }}
                                  className="w-4 h-4 rounded bg-grid-accent flex items-center justify-center shadow-[0_0_10px_rgba(0,240,255,0.5)]"
                                >
                                  <Check className="w-3 h-3 text-grid-bg" />
                                </motion.div>
                              ) : (
                                <div className="w-4 h-4 rounded border border-grid-border group-hover/perm:border-grid-accent/50 transition-colors" />
                              )}
                            </motion.div>
                            <div className="flex-1 min-w-0">
                              <div className="flex items-center gap-1.5">
                                <span className="text-xs font-mono text-grid-muted">
                                  {permission.action}
                                </span>
                                {permission.is_system && (
                                  <Lock className="w-3 h-3 text-grid-dim" />
                                )}
                              </div>
                              {permission.description && (
                                <p className="text-2xs text-grid-dim truncate mt-0.5">
                                  {permission.description}
                                </p>
                              )}
                            </div>
                          </motion.button>
                        ))}
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </motion.div>
            ))
          )}
        </AnimatePresence>
      </div>

      {/* Selected Count */}
      <div className="flex items-center justify-between pt-3 border-t border-grid-border/50">
        <div className="flex items-center gap-2 text-sm">
          <Sparkles className="w-4 h-4 text-grid-accent" />
          <span className="text-grid-muted">
            <span className="font-mono text-grid-accent">{selectedIds.length}</span>
            {' '}permission{selectedIds.length !== 1 ? 's' : ''} selected
          </span>
        </div>
        {selectedIds.length > 0 && (
          <motion.div
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            className="w-2 h-2 rounded-full bg-grid-accent animate-pulse shadow-[0_0_10px_rgba(0,240,255,0.5)]"
          />
        )}
      </div>
    </div>
  );
}

/**
 * Stat Card Component
 */
interface StatCardProps {
  icon: React.ReactNode;
  label: string;
  value: number;
  color: 'accent' | 'purple' | 'success';
  index: number;
}

function StatCard({ icon, label, value, color, index }: StatCardProps) {
  const colorClasses = {
    accent: 'text-grid-accent border-grid-accent/30 bg-grid-accent/5',
    purple: 'text-purple-400 border-purple-500/30 bg-purple-500/5',
    success: 'text-grid-success border-grid-success/30 bg-grid-success/5',
  };

  return (
    <motion.div
      variants={itemVariants}
      className={`
        metric-card-neural relative overflow-hidden
        border ${colorClasses[color]}
      `}
    >
      {/* Background glow */}
      <div className={`
        absolute -top-10 -right-10 w-20 h-20 rounded-full blur-2xl opacity-30
        ${color === 'accent' ? 'bg-grid-accent' : color === 'purple' ? 'bg-purple-500' : 'bg-grid-success'}
      `} />

      <div className="relative z-10">
        <div className="flex items-center justify-between mb-3">
          <span className="data-label">{label}</span>
          <motion.div
            whileHover={{ rotate: 15, scale: 1.1 }}
            transition={{ type: 'spring', stiffness: 400 }}
          >
            {icon}
          </motion.div>
        </div>
        <motion.div
          className={`data-value-lg ${colorClasses[color].split(' ')[0]}`}
          initial={{ opacity: 0, scale: 0.5 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: index * 0.1 + 0.2, type: 'spring' }}
        >
          {value}
        </motion.div>
      </div>
    </motion.div>
  );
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
  const [viewMode, setViewMode] = useState<'cards' | 'table'>('cards');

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
  const [saveSuccess, setSaveSuccess] = useState(false);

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

    if (!formData.name.trim()) {
      errors.name = 'Role name is required';
    } else if (formData.name.length < 2 || formData.name.length > 50) {
      errors.name = 'Role name must be 2-50 characters';
    }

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
      const permissionSlugs = allPermissions
        .filter(p => formData.permission_ids.includes(p.id))
        .map(p => `${p.resource}:${p.action}`);

      const createData: RoleCreate = {
        name: formData.name,
        slug: formData.slug,
        description: formData.description || undefined,
        organization_id: 1,
        permissions: permissionSlugs,
      };

      await roleApi.createRole(createData);
      setSaveSuccess(true);
      setTimeout(() => {
        setSaveSuccess(false);
        showToast('success', 'Role created successfully');
        setShowCreateModal(false);
        resetForm();
        fetchRoles();
      }, 500);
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
      setSaveSuccess(true);
      setTimeout(() => {
        setSaveSuccess(false);
        showToast('success', 'Role updated successfully');
        setShowEditModal(false);
        resetForm();
        fetchRoles();
      }, 500);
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
      setSaveSuccess(true);
      setTimeout(() => {
        setSaveSuccess(false);
        showToast('success', 'Permissions updated successfully');
        setShowPermissionsModal(false);
        resetForm();
        fetchRoles();
      }, 500);
    } catch (error: unknown) {
      showToast('error', formatApiError(error, 'Failed to update permissions'));
    } finally {
      setFormLoading(false);
    }
  };

  const handleDelete = async () => {
    if (!selectedRole) return;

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
    setSaveSuccess(false);
  };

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
        <div className="flex items-center gap-3">
          <motion.div
            className={`
              w-10 h-10 rounded-xl flex items-center justify-center
              border backdrop-blur-sm
              ${row.is_system
                ? 'bg-purple-500/15 border-purple-500/30'
                : 'bg-grid-accent/15 border-grid-accent/30'
              }
            `}
            whileHover={{ scale: 1.1 }}
          >
            {row.is_system ? (
              <Lock className="w-4 h-4 text-purple-400" />
            ) : (
              <Shield className="w-4 h-4 text-grid-accent" />
            )}
          </motion.div>
          <div>
            <div className="font-display font-medium text-grid-text">{String(value)}</div>
            <div className="text-xs text-grid-muted font-mono">{row.slug}</div>
          </div>
        </div>
      ),
    },
    {
      id: 'description',
      header: 'Description',
      accessor: 'description',
      cell: (value) => (
        <span className="text-grid-muted text-sm">{(value as string | null) || '-'}</span>
      ),
    },
    {
      id: 'permissions',
      header: 'Permissions',
      accessor: (row) => row.permissions.length,
      sortable: true,
      cell: (value, row) => (
        <GlowBadge
          count={Number(value)}
          label="perms"
          color={row.is_system ? 'purple' : 'accent'}
        />
      ),
    },
    {
      id: 'user_count',
      header: 'Users',
      accessor: 'user_count',
      sortable: true,
      cell: (value) => (
        <div className="flex items-center gap-1.5 text-grid-muted">
          <Users className="w-4 h-4" />
          <span className="font-mono">{(value as number | undefined) || 0}</span>
        </div>
      ),
    },
    {
      id: 'is_system',
      header: 'Type',
      accessor: 'is_system',
      sortable: true,
      cell: (value) => (
        <span className={`badge ${value ? 'badge-isdp' : 'badge-muted'}`}>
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
          <span className="badge-warning">Default</span>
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
              <motion.button
                onClick={(e) => {
                  e.stopPropagation();
                  openPermissionsModal(row);
                }}
                className="px-3 py-1.5 rounded-lg text-xs bg-grid-accent/15 text-grid-accent border border-grid-accent/30 hover:bg-grid-accent/25 transition-all"
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
              >
                Permissions
              </motion.button>
              {!row.is_system && (
                <motion.button
                  onClick={(e) => {
                    e.stopPropagation();
                    openEditModal(row);
                  }}
                  className="p-1.5 rounded-lg hover:bg-grid-panel transition-colors"
                  whileHover={{ scale: 1.1 }}
                  whileTap={{ scale: 0.95 }}
                >
                  <Edit className="w-4 h-4 text-grid-accent" />
                </motion.button>
              )}
            </>
          )}
          {hasPermission('roles:delete') && !row.is_system && (
            <motion.button
              onClick={(e) => {
                e.stopPropagation();
                openDeleteModal(row);
              }}
              className="p-1.5 rounded-lg hover:bg-grid-danger/10 transition-colors"
              whileHover={{ scale: 1.1 }}
              whileTap={{ scale: 0.95 }}
            >
              <Trash2 className="w-4 h-4 text-grid-danger" />
            </motion.button>
          )}
        </div>
      ),
    },
  ];

  // ============================================
  // Computed Values
  // ============================================

  const systemRolesCount = roles.filter(r => r.is_system).length;
  const customRolesCount = roles.filter(r => !r.is_system).length;

  // ============================================
  // Render
  // ============================================

  return (
    <div className="relative min-h-screen">
      {/* Background Effects */}
      <AnimatedGrid opacity={0.02} />
      <ScanLine speed={12} />
      <EnergyParticles count={10} />

      <div className="relative z-10 p-6 space-y-6">
        {/* Toast Notification */}
        <AnimatePresence>
          {toast && (
            <motion.div
              initial={{ opacity: 0, y: -20, x: 20 }}
              animate={{ opacity: 1, y: 0, x: 0 }}
              exit={{ opacity: 0, y: -20, x: 20 }}
              className={`
                fixed top-4 right-4 z-50 px-5 py-3 rounded-xl shadow-lg
                flex items-center gap-3 backdrop-blur-md border
                ${toast.type === 'success'
                  ? 'bg-grid-success/20 border-grid-success/40 text-grid-success'
                  : 'bg-grid-danger/20 border-grid-danger/40 text-grid-danger'
                }
              `}
            >
              {toast.type === 'success' ? (
                <ShieldCheck className="w-5 h-5" />
              ) : (
                <AlertTriangle className="w-5 h-5" />
              )}
              <span className="font-medium">{toast.message}</span>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex items-center justify-between"
        >
          <div>
            <h1 className="text-3xl font-display font-bold text-grid-text tracking-wide flex items-center gap-3">
              <motion.div
                className="w-10 h-10 rounded-xl bg-grid-accent/20 border border-grid-accent/30 flex items-center justify-center"
                whileHover={{ rotate: 15 }}
              >
                <ShieldCheck className="w-5 h-5 text-grid-accent" />
              </motion.div>
              Role Management
            </h1>
            <p className="text-grid-muted mt-2 font-body">
              Manage roles and their permissions across the system
            </p>
          </div>
          <div className="flex items-center gap-3">
            {/* View Toggle */}
            <div className="flex items-center gap-1 p-1 bg-grid-surface rounded-lg border border-grid-border/50">
              <button
                onClick={() => setViewMode('cards')}
                className={`px-3 py-1.5 rounded-md text-sm font-medium transition-all ${
                  viewMode === 'cards'
                    ? 'bg-grid-accent text-grid-bg'
                    : 'text-grid-muted hover:text-grid-text'
                }`}
              >
                Cards
              </button>
              <button
                onClick={() => setViewMode('table')}
                className={`px-3 py-1.5 rounded-md text-sm font-medium transition-all ${
                  viewMode === 'table'
                    ? 'bg-grid-accent text-grid-bg'
                    : 'text-grid-muted hover:text-grid-text'
                }`}
              >
                Table
              </button>
            </div>
            {hasPermission('roles:create') && (
              <motion.button
                onClick={openCreateModal}
                className="btn-primary flex items-center gap-2"
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
              >
                <Plus className="w-5 h-5" />
                Create Role
              </motion.button>
            )}
          </div>
        </motion.div>

        {/* Stats Cards */}
        <motion.div
          variants={containerVariants}
          initial="hidden"
          animate="visible"
          className="grid grid-cols-3 gap-4"
        >
          <StatCard
            icon={<ShieldCheck className="w-6 h-6 text-grid-accent" />}
            label="Total Roles"
            value={totalRoles}
            color="accent"
            index={0}
          />
          <StatCard
            icon={<Lock className="w-6 h-6 text-purple-400" />}
            label="System Roles"
            value={systemRolesCount}
            color="purple"
            index={1}
          />
          <StatCard
            icon={<Shield className="w-6 h-6 text-grid-success" />}
            label="Custom Roles"
            value={customRolesCount}
            color="success"
            index={2}
          />
        </motion.div>

        {/* Roles Display */}
        {viewMode === 'cards' ? (
          <motion.div
            variants={containerVariants}
            initial="hidden"
            animate="visible"
            className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"
          >
            {loading ? (
              // Loading skeletons
              Array.from({ length: 6 }).map((_, i) => (
                <div key={i} className="panel-elevated p-5 animate-pulse">
                  <div className="flex items-center gap-3 mb-4">
                    <div className="w-12 h-12 rounded-xl bg-grid-surface" />
                    <div className="flex-1">
                      <div className="h-5 w-24 bg-grid-surface rounded mb-2" />
                      <div className="h-3 w-16 bg-grid-surface/50 rounded" />
                    </div>
                  </div>
                  <div className="h-4 w-full bg-grid-surface/30 rounded mb-4" />
                  <div className="flex gap-2">
                    <div className="h-6 w-20 bg-grid-surface/50 rounded" />
                    <div className="h-6 w-16 bg-grid-surface/50 rounded" />
                  </div>
                </div>
              ))
            ) : roles.length === 0 ? (
              <motion.div
                variants={itemVariants}
                className="col-span-full panel-glass p-12 text-center"
              >
                <Shield className="w-16 h-16 mx-auto mb-4 text-grid-muted/50" />
                <h3 className="text-lg font-display text-grid-text mb-2">No Roles Found</h3>
                <p className="text-grid-muted mb-4">Create your first role to get started</p>
                {hasPermission('roles:create') && (
                  <motion.button
                    onClick={openCreateModal}
                    className="btn-primary"
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                  >
                    <Plus className="w-4 h-4 mr-2" />
                    Create Role
                  </motion.button>
                )}
              </motion.div>
            ) : (
              roles.map((role, index) => (
                <RoleCard
                  key={role.id}
                  role={role}
                  index={index}
                  onEdit={() => openEditModal(role)}
                  onEditPermissions={() => openPermissionsModal(role)}
                  onDelete={() => openDeleteModal(role)}
                  canUpdate={hasPermission('roles:update')}
                  canDelete={hasPermission('roles:delete')}
                />
              ))
            )}
          </motion.div>
        ) : (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="panel rounded-2xl border border-grid-border/50 overflow-hidden"
          >
            <DataTable
              data={roles}
              columns={columns}
              loading={loading}
              height={600}
              sortState={sortState}
              onSortChange={setSortState}
              emptyMessage="No roles found"
            />
          </motion.div>
        )}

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
                {saveSuccess ? (
                  <>
                    <Check className="w-4 h-4 mr-1" />
                    Created!
                  </>
                ) : (
                  <>
                    <Save className="w-4 h-4 mr-1" />
                    Create
                  </>
                )}
              </ModalConfirmButton>
            </>
          }
        >
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="space-y-5"
          >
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
            <div className="divider-glow my-4" />
            <div>
              <label className="data-label mb-3 flex items-center gap-2">
                <Key className="w-4 h-4 text-grid-accent" />
                Assign Permissions
              </label>
              <SciFiPermissionCheckbox
                permissions={allPermissions}
                selectedIds={formData.permission_ids}
                onChange={(ids) => setFormData({ ...formData, permission_ids: ids })}
              />
            </div>
          </motion.div>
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
                {saveSuccess ? (
                  <>
                    <Check className="w-4 h-4 mr-1" />
                    Updated!
                  </>
                ) : (
                  <>
                    <Save className="w-4 h-4 mr-1" />
                    Update
                  </>
                )}
              </ModalConfirmButton>
            </>
          }
        >
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="space-y-5"
          >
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
          </motion.div>
        </Modal>

        {/* Edit Permissions Modal */}
        <Modal
          open={showPermissionsModal}
          onClose={() => setShowPermissionsModal(false)}
          title={
            <div className="flex items-center gap-3">
              <motion.div
                className="w-8 h-8 rounded-lg bg-grid-accent/20 border border-grid-accent/30 flex items-center justify-center"
                animate={{ rotate: [0, 5, -5, 0] }}
                transition={{ duration: 2, repeat: Infinity }}
              >
                <Key className="w-4 h-4 text-grid-accent" />
              </motion.div>
              <div>
                <span className="text-grid-text">Edit Permissions</span>
                {selectedRole && (
                  <span className="text-grid-accent ml-2 font-mono text-sm">
                    {selectedRole.name}
                  </span>
                )}
              </div>
            </div>
          }
          size="xl"
          footer={
            <>
              <ModalCancelButton onClick={() => setShowPermissionsModal(false)} />
              <ModalConfirmButton onClick={handleUpdatePermissions} loading={formLoading}>
                {saveSuccess ? (
                  <>
                    <Check className="w-4 h-4 mr-1" />
                    Saved!
                  </>
                ) : (
                  <>
                    <Save className="w-4 h-4 mr-1" />
                    Save Permissions
                  </>
                )}
              </ModalConfirmButton>
            </>
          }
        >
          <SciFiPermissionCheckbox
            permissions={allPermissions}
            selectedIds={formData.permission_ids}
            onChange={(ids) => setFormData({ ...formData, permission_ids: ids })}
          />
        </Modal>

        {/* Delete Confirmation Modal */}
        <Modal
          open={showDeleteModal}
          onClose={() => setShowDeleteModal(false)}
          title={
            <div className="flex items-center gap-2 text-grid-danger">
              <AlertTriangle className="w-5 h-5" />
              Delete Role
            </div>
          }
          size="sm"
          footer={
            <>
              <ModalCancelButton onClick={() => setShowDeleteModal(false)} />
              <ModalConfirmButton onClick={handleDelete} loading={formLoading} variant="danger">
                <Trash2 className="w-4 h-4 mr-1" />
                Delete
              </ModalConfirmButton>
            </>
          }
        >
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="space-y-4"
          >
            <p className="text-grid-text">
              Are you sure you want to delete role{' '}
              <strong className="text-grid-accent">{selectedRole?.name}</strong>?
            </p>
            <div className="panel-inset p-3 rounded-lg border-l-2 border-grid-danger">
              <p className="text-sm text-grid-danger flex items-start gap-2">
                <AlertTriangle className="w-4 h-4 mt-0.5 flex-shrink-0" />
                This action cannot be undone. Users with this role will lose associated permissions.
              </p>
            </div>
            {selectedRole && (
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="panel-inset rounded-xl p-4 space-y-3"
              >
                <div className="flex justify-between items-center">
                  <span className="text-sm text-grid-muted">Role Name</span>
                  <span className="text-sm font-medium text-grid-text">{selectedRole.name}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm text-grid-muted">Slug</span>
                  <span className="text-sm font-mono text-grid-muted">{selectedRole.slug}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm text-grid-muted">Users</span>
                  <span className="text-sm font-mono text-grid-warning">
                    {selectedRole.user_count || 0} users affected
                  </span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm text-grid-muted">Permissions</span>
                  <span className="text-sm font-mono text-grid-accent">
                    {selectedRole.permissions.length} permissions
                  </span>
                </div>
              </motion.div>
            )}
          </motion.div>
        </Modal>
      </div>
    </div>
  );
}

export default RolesPage;
