/**
 * OrganizationsPage - Organization Management Interface
 *
 * Electric Control Room Design v3.0
 *
 * Features:
 * - Organization tree with panel styling and animations
 * - Organization details with elevated panel
 * - Members avatar group display
 * - Animated form inputs with validation
 * - Framer Motion entrance animations
 */

import { useState, useEffect, useCallback, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Plus,
  Edit,
  Trash2,
  Building2,
  Search,
  ChevronRight,
  ChevronDown,
  Users,
  Activity,
  Settings,
  Shield,
  Zap,
  Network,
  FolderTree,
  Info,
  Calendar,
  Hash,
  Link2,
  AlertTriangle,
} from 'lucide-react';
import { orgApi } from '../../api/orgApi';
import type { Organization, OrganizationCreate, OrganizationUpdate } from '../../types/auth';
import { Modal, ModalCancelButton, ModalConfirmButton } from '../../components/ui/Modal';
import { TextInput, Textarea } from '../../components/ui/FormInput';
import { useAuthStore } from '../../stores/authStore';
import { formatApiError } from '../../utils/errorHandler';
import { AnimatedGrid, DataStream } from '../../components/effects';
import { useMobile } from '../../hooks/useMobile';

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

interface OrgTreeNode extends Organization {
  children?: OrgTreeNode[];
  level: number;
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
  hidden: { opacity: 0, y: 20 },
  visible: {
    opacity: 1,
    y: 0,
    transition: {
      type: 'spring',
      stiffness: 300,
      damping: 24,
    },
  },
};

const treeNodeVariants = {
  hidden: { opacity: 0, x: -20 },
  visible: {
    opacity: 1,
    x: 0,
    transition: {
      type: 'spring',
      stiffness: 400,
      damping: 25,
    },
  },
  exit: {
    opacity: 0,
    x: -20,
    transition: { duration: 0.2 },
  },
};

const expandVariants = {
  collapsed: { height: 0, opacity: 0 },
  expanded: {
    height: 'auto',
    opacity: 1,
    transition: {
      height: { type: 'spring', stiffness: 300, damping: 30 },
      opacity: { duration: 0.2, delay: 0.1 },
    },
  },
};

const detailPanelVariants = {
  hidden: { opacity: 0, scale: 0.95, x: 20 },
  visible: {
    opacity: 1,
    scale: 1,
    x: 0,
    transition: {
      type: 'spring',
      stiffness: 300,
      damping: 25,
    },
  },
  exit: {
    opacity: 0,
    scale: 0.95,
    x: 20,
    transition: { duration: 0.2 },
  },
};

const glowPulse = {
  initial: { boxShadow: '0 0 0 0 rgba(0, 240, 255, 0)' },
  animate: {
    boxShadow: [
      '0 0 0 0 rgba(0, 240, 255, 0.4)',
      '0 0 20px 4px rgba(0, 240, 255, 0.2)',
      '0 0 0 0 rgba(0, 240, 255, 0)',
    ],
    transition: {
      duration: 2,
      repeat: Infinity,
      ease: 'easeInOut',
    },
  },
};

// ============================================
// Sub Components
// ============================================

interface OrgTreeItemProps {
  org: OrgTreeNode;
  selectedId: number | null;
  expandedIds: Set<number>;
  onSelect: (org: Organization) => void;
  onToggleExpand: (id: number) => void;
  onEdit: (org: Organization) => void;
  onDelete: (org: Organization) => void;
  canEdit: boolean;
}

function OrgTreeItem({
  org,
  selectedId,
  expandedIds,
  onSelect,
  onToggleExpand,
  onEdit,
  onDelete,
  canEdit,
}: OrgTreeItemProps) {
  const isSelected = selectedId === org.id;
  const isExpanded = expandedIds.has(org.id);
  const hasChildren = org.children && org.children.length > 0;

  return (
    <motion.div
      variants={treeNodeVariants}
      initial="hidden"
      animate="visible"
      exit="exit"
      layout
    >
      {/* Tree Node */}
      <motion.div
        className={`
          relative flex items-center gap-3 px-4 py-3 rounded-xl cursor-pointer
          transition-all duration-300 group
          ${isSelected
            ? 'bg-gradient-to-r from-grid-accent/20 to-grid-accent/5 border border-grid-accent/50'
            : 'hover:bg-grid-panel/60 border border-transparent hover:border-grid-border/50'
          }
        `}
        style={{ marginLeft: `${org.level * 20}px` }}
        onClick={() => onSelect(org)}
        whileHover={{ scale: 1.01 }}
        whileTap={{ scale: 0.99 }}
        {...(isSelected ? glowPulse : {})}
      >
        {/* Expand/Collapse Button */}
        {hasChildren ? (
          <motion.button
            className="p-1 rounded-lg hover:bg-grid-border/30 transition-colors"
            onClick={(e) => {
              e.stopPropagation();
              onToggleExpand(org.id);
            }}
            animate={{ rotate: isExpanded ? 90 : 0 }}
            transition={{ type: 'spring', stiffness: 300, damping: 20 }}
          >
            <ChevronRight className="w-4 h-4 text-grid-muted" />
          </motion.button>
        ) : (
          <div className="w-6" />
        )}

        {/* Organization Icon */}
        <motion.div
          className={`
            w-10 h-10 rounded-xl flex items-center justify-center
            ${isSelected
              ? 'bg-grid-accent/20 border border-grid-accent/40'
              : 'bg-grid-surface border border-grid-border/50'
            }
          `}
          whileHover={{ scale: 1.05 }}
        >
          {org.logo_url ? (
            <img src={org.logo_url} alt={org.name} className="w-6 h-6 rounded object-cover" />
          ) : (
            <Building2 className={`w-5 h-5 ${isSelected ? 'text-grid-accent' : 'text-grid-muted'}`} />
          )}
        </motion.div>

        {/* Organization Info */}
        <div className="flex-1 min-w-0">
          <div className={`font-semibold truncate ${isSelected ? 'text-grid-accent' : 'text-grid-text'}`}>
            {org.name}
          </div>
          <div className="text-xs text-grid-muted font-mono truncate">{org.slug}</div>
        </div>

        {/* Status Indicator */}
        <motion.div
          className={`
            w-2.5 h-2.5 rounded-full
            ${org.is_active
              ? 'bg-grid-success shadow-[0_0_8px_rgba(0,255,145,0.6)]'
              : 'bg-grid-muted'
            }
          `}
          animate={org.is_active ? {
            scale: [1, 1.2, 1],
            opacity: [1, 0.8, 1],
          } : {}}
          transition={{ duration: 2, repeat: Infinity }}
        />

        {/* Action Buttons (visible on hover) */}
        {canEdit && (
          <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
            <motion.button
              className="p-1.5 rounded-lg hover:bg-grid-accent/20 transition-colors"
              onClick={(e) => {
                e.stopPropagation();
                onEdit(org);
              }}
              whileHover={{ scale: 1.1 }}
              whileTap={{ scale: 0.9 }}
            >
              <Edit className="w-4 h-4 text-grid-accent" />
            </motion.button>
            <motion.button
              className="p-1.5 rounded-lg hover:bg-grid-danger/20 transition-colors"
              onClick={(e) => {
                e.stopPropagation();
                onDelete(org);
              }}
              whileHover={{ scale: 1.1 }}
              whileTap={{ scale: 0.9 }}
            >
              <Trash2 className="w-4 h-4 text-grid-danger" />
            </motion.button>
          </div>
        )}
      </motion.div>

      {/* Children (Expandable) */}
      <AnimatePresence>
        {hasChildren && isExpanded && (
          <motion.div
            variants={expandVariants}
            initial="collapsed"
            animate="expanded"
            exit="collapsed"
            className="overflow-hidden"
          >
            {org.children?.map((child) => (
              <OrgTreeItem
                key={child.id}
                org={child}
                selectedId={selectedId}
                expandedIds={expandedIds}
                onSelect={onSelect}
                onToggleExpand={onToggleExpand}
                onEdit={onEdit}
                onDelete={onDelete}
                canEdit={canEdit}
              />
            ))}
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

// Stats Card Component
interface StatsCardProps {
  icon: React.ReactNode;
  label: string;
  value: string | number;
  trend?: { value: number; positive: boolean };
  color?: 'accent' | 'success' | 'warning' | 'danger';
}

function StatsCard({ icon, label, value, trend, color = 'accent' }: StatsCardProps) {
  const colorClasses = {
    accent: 'text-grid-accent border-grid-accent/30 bg-grid-accent/10',
    success: 'text-grid-success border-grid-success/30 bg-grid-success/10',
    warning: 'text-grid-warning border-grid-warning/30 bg-grid-warning/10',
    danger: 'text-grid-danger border-grid-danger/30 bg-grid-danger/10',
  };

  return (
    <motion.div
      className="panel p-4 flex items-center gap-4"
      variants={itemVariants}
      whileHover={{ scale: 1.02, y: -2 }}
    >
      <div className={`w-12 h-12 rounded-xl flex items-center justify-center border ${colorClasses[color]}`}>
        {icon}
      </div>
      <div className="flex-1">
        <div className="text-xs text-grid-muted uppercase tracking-wider font-mono">{label}</div>
        <div className="text-2xl font-bold font-display text-grid-text">{value}</div>
        {trend && (
          <div className={`text-xs font-mono ${trend.positive ? 'text-grid-success' : 'text-grid-danger'}`}>
            {trend.positive ? '+' : ''}{trend.value}%
          </div>
        )}
      </div>
    </motion.div>
  );
}

// Avatar Group Component
interface AvatarGroupProps {
  count: number;
  max?: number;
}

function AvatarGroup({ count, max = 5 }: AvatarGroupProps) {
  const displayCount = Math.min(count, max);
  const remaining = count - max;

  return (
    <div className="flex items-center -space-x-2">
      {Array.from({ length: displayCount }).map((_, i) => (
        <motion.div
          key={i}
          className="w-8 h-8 rounded-full bg-gradient-to-br from-grid-accent/40 to-grid-accent/20
                     border-2 border-grid-surface flex items-center justify-center"
          initial={{ opacity: 0, scale: 0 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: i * 0.05 }}
          whileHover={{ scale: 1.1, zIndex: 10 }}
        >
          <Users className="w-4 h-4 text-grid-accent" />
        </motion.div>
      ))}
      {remaining > 0 && (
        <motion.div
          className="w-8 h-8 rounded-full bg-grid-panel border-2 border-grid-surface
                     flex items-center justify-center text-xs font-mono text-grid-muted"
          initial={{ opacity: 0, scale: 0 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: displayCount * 0.05 }}
        >
          +{remaining}
        </motion.div>
      )}
    </div>
  );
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
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedOrg, setSelectedOrg] = useState<Organization | null>(null);
  const [expandedIds, setExpandedIds] = useState<Set<number>>(new Set());

  // Modal states
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [showDeleteModal, setShowDeleteModal] = useState(false);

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
        page: 1,
        size: 100,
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
  }, [searchQuery]);

  useEffect(() => {
    fetchOrganizations();
  }, [fetchOrganizations]);

  // Build organization tree
  const orgTree = useMemo<OrgTreeNode[]>(() => {
    // For now, treat all orgs as root level (flat list)
    // This can be extended to support parent_id relationships
    return organizations.map(org => ({
      ...org,
      level: 0,
      children: [],
    }));
  }, [organizations]);

  // Filter tree based on search
  const filteredTree = useMemo(() => {
    if (!searchQuery) return orgTree;
    return orgTree.filter(org =>
      org.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      org.slug.toLowerCase().includes(searchQuery.toLowerCase())
    );
  }, [orgTree, searchQuery]);

  // Calculate stats
  const stats = useMemo(() => ({
    total: totalOrgs,
    active: organizations.filter(o => o.is_active).length,
    inactive: organizations.filter(o => !o.is_active).length,
  }), [organizations, totalOrgs]);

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

    if (!formData.name.trim()) {
      errors.name = 'Organization name is required';
    } else if (formData.name.length < 2 || formData.name.length > 100) {
      errors.name = 'Organization name must be 2-100 characters';
    }

    if (!formData.slug.trim()) {
      errors.slug = 'Slug is required';
    } else if (!/^[a-z0-9-]+$/.test(formData.slug)) {
      errors.slug = 'Slug must be lowercase letters, numbers, and hyphens only';
    }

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
      if (selectedOrg?.id === org.id) {
        setSelectedOrg({ ...org, is_active: !org.is_active });
      }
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
  };

  const handleNameChange = (name: string) => {
    setFormData({
      ...formData,
      name,
      slug: name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''),
    });
  };

  const handleToggleExpand = (id: number) => {
    setExpandedIds(prev => {
      const newSet = new Set(prev);
      if (newSet.has(id)) {
        newSet.delete(id);
      } else {
        newSet.add(id);
      }
      return newSet;
    });
  };

  // ============================================
  // Render
  // ============================================

  if (!isSuperAdmin) {
    return (
      <motion.div
        className="relative min-h-[60vh] flex flex-col items-center justify-center text-center p-6"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
      >
        <AnimatedGrid opacity={0.02} />
        <motion.div
          className="panel-elevated p-8 max-w-md"
          initial={{ scale: 0.9, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          transition={{ type: 'spring', stiffness: 300, damping: 25 }}
        >
          <motion.div
            className="w-20 h-20 rounded-2xl bg-grid-danger/20 border border-grid-danger/30
                       flex items-center justify-center mb-6 mx-auto"
            animate={{
              boxShadow: [
                '0 0 20px rgba(255, 55, 90, 0.2)',
                '0 0 40px rgba(255, 55, 90, 0.4)',
                '0 0 20px rgba(255, 55, 90, 0.2)',
              ],
            }}
            transition={{ duration: 2, repeat: Infinity }}
          >
            <Shield className="w-10 h-10 text-grid-danger" />
          </motion.div>
          <h1 className="text-2xl font-display font-bold text-grid-text mb-2">Access Denied</h1>
          <p className="text-grid-muted">
            You need super administrator privileges to access organization management.
          </p>
        </motion.div>
      </motion.div>
    );
  }

  return (
    <motion.div
      className="relative min-h-screen p-6"
      initial="hidden"
      animate="visible"
      variants={containerVariants}
    >
      {/* Background Effects */}
      <AnimatedGrid opacity={0.02} />
      <DataStream count={6} className="opacity-30" />

      {/* Toast Notification */}
      <AnimatePresence>
        {toast && (
          <motion.div
            className={`
              fixed top-4 right-4 z-50 px-5 py-4 rounded-xl shadow-lg backdrop-blur-lg
              border flex items-center gap-3
              ${toast.type === 'success'
                ? 'bg-grid-success/20 border-grid-success/40 text-grid-success'
                : 'bg-grid-danger/20 border-grid-danger/40 text-grid-danger'
              }
            `}
            initial={{ opacity: 0, y: -20, scale: 0.9 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -20, scale: 0.9 }}
          >
            {toast.type === 'success' ? (
              <Zap className="w-5 h-5" />
            ) : (
              <AlertTriangle className="w-5 h-5" />
            )}
            <span className="font-medium">{toast.message}</span>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Header */}
      <motion.div className="flex items-center justify-between mb-8" variants={itemVariants}>
        <div className="flex items-center gap-4">
          <motion.div
            className="w-14 h-14 rounded-2xl bg-gradient-to-br from-grid-accent/30 to-grid-accent/10
                       border border-grid-accent/30 flex items-center justify-center"
            whileHover={{ scale: 1.05, rotate: 5 }}
          >
            <Network className="w-7 h-7 text-grid-accent" />
          </motion.div>
          <div>
            <h1 className="text-3xl font-display font-bold text-grid-text">
              Organization Management
            </h1>
            <p className="text-grid-muted mt-1">
              Manage organizational structure and hierarchies
            </p>
          </div>
        </div>
        <motion.button
          onClick={openCreateModal}
          className="btn-primary flex items-center gap-2"
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
        >
          <Plus className="w-5 h-5" />
          Create Organization
        </motion.button>
      </motion.div>

      {/* Stats Cards */}
      <motion.div className="grid grid-cols-3 gap-4 mb-8" variants={containerVariants}>
        <StatsCard
          icon={<Building2 className="w-6 h-6 text-grid-accent" />}
          label="Total Organizations"
          value={stats.total}
          color="accent"
        />
        <StatsCard
          icon={<Activity className="w-6 h-6 text-grid-success" />}
          label="Active"
          value={stats.active}
          color="success"
        />
        <StatsCard
          icon={<Settings className="w-6 h-6 text-grid-muted" />}
          label="Inactive"
          value={stats.inactive}
          color="warning"
        />
      </motion.div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-12 gap-6">
        {/* Organization Tree Panel */}
        <motion.div className="col-span-5" variants={itemVariants}>
          <div className="panel h-[calc(100vh-340px)] flex flex-col">
            {/* Panel Header */}
            <div className="p-4 border-b border-grid-border/50">
              <div className="flex items-center gap-3 mb-4">
                <FolderTree className="w-5 h-5 text-grid-accent" />
                <span className="font-semibold text-grid-text">Organization Tree</span>
                <span className="badge-accent ml-auto">{filteredTree.length}</span>
              </div>
              {/* Search */}
              <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-grid-muted" />
                <input
                  type="text"
                  placeholder="Search organizations..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="input pl-10 py-2 text-sm"
                />
              </div>
            </div>

            {/* Tree Content */}
            <div className="flex-1 overflow-y-auto p-4 space-y-2 scrollbar-thin">
              {loading ? (
                <div className="flex items-center justify-center h-full">
                  <motion.div
                    className="ring-loader"
                    animate={{ rotate: 360 }}
                    transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
                  />
                </div>
              ) : filteredTree.length === 0 ? (
                <motion.div
                  className="flex flex-col items-center justify-center h-full text-center"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                >
                  <Building2 className="w-12 h-12 text-grid-muted/50 mb-3" />
                  <p className="text-grid-muted">No organizations found</p>
                </motion.div>
              ) : (
                <AnimatePresence>
                  {filteredTree.map((org) => (
                    <OrgTreeItem
                      key={org.id}
                      org={org}
                      selectedId={selectedOrg?.id ?? null}
                      expandedIds={expandedIds}
                      onSelect={setSelectedOrg}
                      onToggleExpand={handleToggleExpand}
                      onEdit={openEditModal}
                      onDelete={openDeleteModal}
                      canEdit={isSuperAdmin}
                    />
                  ))}
                </AnimatePresence>
              )}
            </div>
          </div>
        </motion.div>

        {/* Organization Details Panel */}
        <motion.div className="col-span-7" variants={itemVariants}>
          <AnimatePresence mode="wait">
            {selectedOrg ? (
              <motion.div
                key={selectedOrg.id}
                className="panel-elevated h-[calc(100vh-340px)] flex flex-col"
                variants={detailPanelVariants}
                initial="hidden"
                animate="visible"
                exit="exit"
              >
                {/* Detail Header */}
                <div className="p-6 border-b border-grid-border/50">
                  <div className="flex items-start justify-between">
                    <div className="flex items-center gap-4">
                      <motion.div
                        className="w-16 h-16 rounded-2xl bg-gradient-to-br from-grid-accent/30 to-grid-accent/10
                                   border border-grid-accent/30 flex items-center justify-center"
                        whileHover={{ scale: 1.05 }}
                      >
                        {selectedOrg.logo_url ? (
                          <img src={selectedOrg.logo_url} alt={selectedOrg.name} className="w-10 h-10 rounded-lg object-cover" />
                        ) : (
                          <Building2 className="w-8 h-8 text-grid-accent" />
                        )}
                      </motion.div>
                      <div>
                        <h2 className="text-2xl font-display font-bold text-grid-text">
                          {selectedOrg.name}
                        </h2>
                        <div className="flex items-center gap-3 mt-1">
                          <span className="text-grid-muted font-mono text-sm">{selectedOrg.slug}</span>
                          <motion.span
                            className={`badge ${selectedOrg.is_active ? 'badge-success' : 'badge-muted'}`}
                            animate={selectedOrg.is_active ? { scale: [1, 1.05, 1] } : {}}
                            transition={{ duration: 2, repeat: Infinity }}
                          >
                            {selectedOrg.is_active ? 'Active' : 'Inactive'}
                          </motion.span>
                        </div>
                      </div>
                    </div>

                    {/* Action Buttons */}
                    <div className="flex items-center gap-2">
                      <motion.button
                        onClick={() => handleToggleStatus(selectedOrg)}
                        className={`btn-sm ${selectedOrg.is_active ? 'btn-secondary' : 'btn-primary'}`}
                        whileHover={{ scale: 1.02 }}
                        whileTap={{ scale: 0.98 }}
                      >
                        {selectedOrg.is_active ? 'Deactivate' : 'Activate'}
                      </motion.button>
                      <motion.button
                        onClick={() => openEditModal(selectedOrg)}
                        className="btn-sm btn-secondary"
                        whileHover={{ scale: 1.02 }}
                        whileTap={{ scale: 0.98 }}
                      >
                        <Edit className="w-4 h-4" />
                      </motion.button>
                      <motion.button
                        onClick={() => openDeleteModal(selectedOrg)}
                        className="btn-sm btn-danger"
                        whileHover={{ scale: 1.02 }}
                        whileTap={{ scale: 0.98 }}
                      >
                        <Trash2 className="w-4 h-4" />
                      </motion.button>
                    </div>
                  </div>
                </div>

                {/* Detail Content */}
                <div className="flex-1 overflow-y-auto p-6 space-y-6 scrollbar-thin">
                  {/* Description */}
                  {selectedOrg.description && (
                    <motion.div
                      className="panel-inset p-4"
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: 0.1 }}
                    >
                      <div className="flex items-center gap-2 text-sm text-grid-muted mb-2">
                        <Info className="w-4 h-4" />
                        <span>Description</span>
                      </div>
                      <p className="text-grid-text">{selectedOrg.description}</p>
                    </motion.div>
                  )}

                  {/* Info Grid */}
                  <div className="grid grid-cols-2 gap-4">
                    <motion.div
                      className="panel-inset p-4"
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: 0.15 }}
                    >
                      <div className="flex items-center gap-2 text-sm text-grid-muted mb-2">
                        <Hash className="w-4 h-4" />
                        <span>Organization ID</span>
                      </div>
                      <p className="text-grid-text font-mono">{selectedOrg.id}</p>
                    </motion.div>

                    <motion.div
                      className="panel-inset p-4"
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: 0.2 }}
                    >
                      <div className="flex items-center gap-2 text-sm text-grid-muted mb-2">
                        <Calendar className="w-4 h-4" />
                        <span>Created</span>
                      </div>
                      <p className="text-grid-text">
                        {new Date(selectedOrg.created_at).toLocaleDateString('en-US', {
                          year: 'numeric',
                          month: 'long',
                          day: 'numeric',
                        })}
                      </p>
                    </motion.div>

                    {selectedOrg.logo_url && (
                      <motion.div
                        className="col-span-2 panel-inset p-4"
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.25 }}
                      >
                        <div className="flex items-center gap-2 text-sm text-grid-muted mb-2">
                          <Link2 className="w-4 h-4" />
                          <span>Logo URL</span>
                        </div>
                        <p className="text-grid-text font-mono text-sm truncate">{selectedOrg.logo_url}</p>
                      </motion.div>
                    )}
                  </div>

                  {/* Members Section */}
                  <motion.div
                    className="panel-inset p-4"
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.3 }}
                  >
                    <div className="flex items-center justify-between mb-4">
                      <div className="flex items-center gap-2 text-sm text-grid-muted">
                        <Users className="w-4 h-4" />
                        <span>Members</span>
                      </div>
                      <span className="badge-accent">12 members</span>
                    </div>
                    <div className="flex items-center justify-between">
                      <AvatarGroup count={12} max={6} />
                      <motion.button
                        className="text-sm text-grid-accent hover:underline"
                        whileHover={{ x: 3 }}
                      >
                        View all members
                      </motion.button>
                    </div>
                  </motion.div>

                  {/* Sub-Organizations Section (placeholder) */}
                  <motion.div
                    className="panel-inset p-4"
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.35 }}
                  >
                    <div className="flex items-center justify-between mb-4">
                      <div className="flex items-center gap-2 text-sm text-grid-muted">
                        <FolderTree className="w-4 h-4" />
                        <span>Sub-Organizations</span>
                      </div>
                      <span className="badge-muted">0 sub-orgs</span>
                    </div>
                    <p className="text-grid-dim text-sm">
                      No sub-organizations found. Create a child organization to build your hierarchy.
                    </p>
                  </motion.div>
                </div>
              </motion.div>
            ) : (
              <motion.div
                className="panel-elevated h-[calc(100vh-340px)] flex flex-col items-center justify-center text-center p-8"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
              >
                <motion.div
                  className="w-20 h-20 rounded-2xl bg-grid-surface border border-grid-border/50
                             flex items-center justify-center mb-6"
                  animate={{ y: [0, -5, 0] }}
                  transition={{ duration: 3, repeat: Infinity }}
                >
                  <Building2 className="w-10 h-10 text-grid-muted" />
                </motion.div>
                <h3 className="text-xl font-display font-semibold text-grid-text mb-2">
                  Select an Organization
                </h3>
                <p className="text-grid-muted max-w-sm">
                  Choose an organization from the tree on the left to view its details and manage settings.
                </p>
              </motion.div>
            )}
          </AnimatePresence>
        </motion.div>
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
              <Zap className="w-4 h-4 mr-2" />
              Create
            </ModalConfirmButton>
          </>
        }
      >
        <motion.div
          className="space-y-5"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
        >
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
        </motion.div>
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
              <Zap className="w-4 h-4 mr-2" />
              Update
            </ModalConfirmButton>
          </>
        }
      >
        <motion.div
          className="space-y-5"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
        >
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
        </motion.div>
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
              <Trash2 className="w-4 h-4 mr-2" />
              Delete
            </ModalConfirmButton>
          </>
        }
      >
        <motion.div
          className="space-y-4"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <div className="flex items-start gap-3 p-4 rounded-xl bg-grid-danger/10 border border-grid-danger/30">
            <AlertTriangle className="w-5 h-5 text-grid-danger flex-shrink-0 mt-0.5" />
            <div>
              <p className="text-grid-text">
                Are you sure you want to delete <strong className="text-grid-danger">{selectedOrg?.name}</strong>?
              </p>
              <p className="text-sm text-grid-muted mt-1">
                This action cannot be undone. All users and data associated with this organization will be affected.
              </p>
            </div>
          </div>

          {selectedOrg && (
            <motion.div
              className="panel-inset p-4 space-y-3"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.1 }}
            >
              <div className="flex justify-between text-sm">
                <span className="text-grid-muted">Name</span>
                <span className="text-grid-text font-medium">{selectedOrg.name}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-grid-muted">Slug</span>
                <span className="text-grid-text font-mono">{selectedOrg.slug}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-grid-muted">Status</span>
                <span className={selectedOrg.is_active ? 'text-grid-success' : 'text-grid-muted'}>
                  {selectedOrg.is_active ? 'Active' : 'Inactive'}
                </span>
              </div>
            </motion.div>
          )}
        </motion.div>
      </Modal>
    </motion.div>
  );
}

export default OrganizationsPage;
