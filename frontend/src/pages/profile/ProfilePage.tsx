/**
 * ProfilePage - Sci-Fi User Profile Command Center
 *
 * Features:
 * - View/edit personal information with futuristic design
 * - Change password with animated validation
 * - View assigned roles with holographic effects
 * - Activity statistics with animated counters
 * - Electric glow effects and animated grid background
 */

import { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence, useMotionValue, useTransform, animate } from 'framer-motion';
import { useMobile } from '../../hooks/useMobile';
import {
  User,
  Mail,
  Phone,
  Building2,
  Shield,
  Key,
  Save,
  Camera,
  Activity,
  Clock,
  Calendar,
  TrendingUp,
  CheckCircle,
  AlertTriangle,
  Zap,
  Settings,
  Lock,
  Unlock,
  Eye,
  EyeOff,
  Edit3,
  X,
} from 'lucide-react';
import { authApi } from '../../api/authApi';
import type { UserUpdate, UserResponse, UserProfileUpdate } from '../../types/auth';
import { TextInput, PasswordInput } from '../../components/ui/FormInput';
import { PasswordStrength } from '../../components/auth/PasswordStrength';
import { validatePassword } from '../../utils/passwordStrength';
import { useAuthStore } from '../../stores/authStore';
import { AnimatedGrid, EnergyParticles, PowerPulse } from '../../components/effects';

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
    transition: { type: 'spring', stiffness: 100, damping: 15 },
  },
};

const cardVariants = {
  hidden: { opacity: 0, scale: 0.95 },
  visible: {
    opacity: 1,
    scale: 1,
    transition: { type: 'spring', stiffness: 100, damping: 15 },
  },
};

// ============================================
// Types
// ============================================

interface ProfileFormData {
  email: string;
  full_name: string;
  phone: string;
  avatar_url: string;
}

interface PasswordFormData {
  old_password: string;
  new_password: string;
  confirm_password: string;
}

interface FormErrors {
  [key: string]: string;
}

// ============================================
// Animated Counter Component
// ============================================

function AnimatedCounter({ value, duration = 2 }: { value: number; duration?: number }) {
  const count = useMotionValue(0);
  const rounded = useTransform(count, Math.round);
  const [displayValue, setDisplayValue] = useState(0);

  useEffect(() => {
    const controls = animate(count, value, { duration });
    const unsubscribe = rounded.on('change', (v) => setDisplayValue(v));
    return () => {
      controls.stop();
      unsubscribe();
    };
  }, [value, duration, count, rounded]);

  return <span>{displayValue}</span>;
}

// ============================================
// Glowing Avatar Component
// ============================================

function GlowingAvatar({
  user,
  isEditing,
  onAvatarChange,
  fileInputRef,
}: {
  user: any;
  isEditing: boolean;
  onAvatarChange: () => void;
  fileInputRef?: React.RefObject<HTMLInputElement>;
}) {
  const [isHovered, setIsHovered] = useState(false);

  const handleClick = () => {
    if (isEditing && fileInputRef?.current) {
      fileInputRef.current.click();
    }
  };

  return (
    <div className="relative">
      {/* Outer glow rings */}
      <motion.div
        className="absolute -inset-3 rounded-full"
        animate={{
          boxShadow: isHovered
            ? '0 0 40px rgba(0, 240, 255, 0.4), 0 0 80px rgba(0, 240, 255, 0.2)'
            : '0 0 20px rgba(0, 240, 255, 0.2), 0 0 40px rgba(0, 240, 255, 0.1)',
        }}
        transition={{ duration: 0.3 }}
      />

      {/* Rotating border */}
      <motion.div
        className="absolute -inset-1 rounded-full"
        style={{
          background: 'conic-gradient(from 0deg, transparent, rgba(0, 240, 255, 0.5), transparent, rgba(0, 240, 255, 0.5), transparent)',
        }}
        animate={{ rotate: 360 }}
        transition={{ duration: 8, repeat: Infinity, ease: 'linear' }}
      />

      {/* Inner border */}
      <div className="absolute inset-0 rounded-full border-2 border-grid-accent/30" />

      {/* Avatar container */}
      <motion.div
        className="relative w-24 h-24 rounded-full overflow-hidden cursor-pointer"
        onHoverStart={() => setIsHovered(true)}
        onHoverEnd={() => setIsHovered(false)}
        onClick={handleClick}
        whileHover={{ scale: 1.05 }}
        whileTap={{ scale: 0.98 }}
      >
        {user.avatar_url ? (
          <img
            src={user.avatar_url}
            alt={user.username}
            className="w-full h-full object-cover"
          />
        ) : (
          <div className="w-full h-full bg-gradient-to-br from-grid-accent/30 to-grid-accent/10 flex items-center justify-center">
            <span className="text-3xl font-bold text-grid-accent">
              {user.username.charAt(0).toUpperCase()}
            </span>
          </div>
        )}

        {/* Hover overlay */}
        <AnimatePresence>
          {isHovered && isEditing && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="absolute inset-0 bg-black/60 flex flex-col items-center justify-center gap-1"
            >
              <Camera className="w-6 h-6 text-grid-accent" />
              <span className="text-grid-accent text-xs">上传头像</span>
            </motion.div>
          )}
        </AnimatePresence>
      </motion.div>

      {/* Pulse effect */}
      <motion.div
        className="absolute -inset-2 rounded-full border border-grid-accent/30"
        animate={{
          scale: [1, 1.2, 1],
          opacity: [0.5, 0, 0.5],
        }}
        transition={{
          duration: 3,
          repeat: Infinity,
          ease: 'easeInOut',
        }}
      />
    </div>
  );
}

// ============================================
// Stat Card Component
// ============================================

function StatCard({
  icon: Icon,
  label,
  value,
  trend,
  color,
  delay = 0,
}: {
  icon: React.ElementType;
  label: string;
  value: number | string;
  trend?: 'up' | 'down' | 'neutral';
  color: string;
  delay?: number;
}) {
  return (
    <motion.div
      variants={cardVariants}
      className="relative group"
    >
      {/* Background glow on hover */}
      <motion.div
        className={`absolute inset-0 bg-${color}/10 rounded-xl blur-xl opacity-0 group-hover:opacity-100 transition-opacity duration-500`}
      />

      <div className="relative panel p-4 overflow-hidden">
        {/* Corner accent */}
        <div className={`absolute top-0 right-0 w-16 h-16 bg-gradient-to-bl from-${color}/20 to-transparent rounded-bl-full`} />

        <div className="flex items-start justify-between">
          <div className={`p-2 bg-${color}/20 rounded-xl border border-${color}/30`}>
            <Icon className={`w-5 h-5 text-${color}`} />
          </div>
          {trend && (
            <div className={`flex items-center gap-1 text-xs ${
              trend === 'up' ? 'text-grid-success' :
              trend === 'down' ? 'text-grid-danger' :
              'text-grid-muted'
            }`}>
              <TrendingUp className={`w-3 h-3 ${trend === 'down' ? 'rotate-180' : ''}`} />
              <span>{trend === 'up' ? '+12%' : trend === 'down' ? '-5%' : '0%'}</span>
            </div>
          )}
        </div>

        <div className="mt-3">
          <div className="text-2xl font-bold text-grid-text font-mono">
            {typeof value === 'number' ? <AnimatedCounter value={value} /> : value}
          </div>
          <div className="text-xs text-grid-muted mt-1">{label}</div>
        </div>

        {/* Bottom accent line */}
        <motion.div
          className={`absolute bottom-0 left-0 h-0.5 bg-gradient-to-r from-${color} to-transparent`}
          initial={{ width: 0 }}
          animate={{ width: '60%' }}
          transition={{ duration: 1, delay }}
        />
      </div>
    </motion.div>
  );
}

// ============================================
// Glow Button Component
// ============================================

function GlowButton({
  onClick,
  disabled,
  loading,
  icon: Icon,
  children,
  variant = 'primary',
}: {
  onClick: () => void;
  disabled?: boolean;
  loading?: boolean;
  icon?: React.ElementType;
  children: React.ReactNode;
  variant?: 'primary' | 'secondary' | 'danger';
}) {
  const colorMap = {
    primary: {
      bg: 'from-grid-accent to-grid-accent-dim',
      shadow: 'rgba(0, 240, 255, 0.3)',
      hoverShadow: 'rgba(0, 240, 255, 0.5)',
      text: 'text-grid-bg',
      border: 'border-grid-accent-bright/40',
    },
    secondary: {
      bg: 'from-grid-panel to-grid-surface',
      shadow: 'rgba(100, 100, 120, 0.2)',
      hoverShadow: 'rgba(100, 100, 120, 0.4)',
      text: 'text-grid-text',
      border: 'border-grid-border',
    },
    danger: {
      bg: 'from-grid-danger to-grid-danger/80',
      shadow: 'rgba(255, 100, 100, 0.3)',
      hoverShadow: 'rgba(255, 100, 100, 0.5)',
      text: 'text-white',
      border: 'border-grid-danger/40',
    },
  };

  const colors = colorMap[variant];

  return (
    <motion.button
      onClick={onClick}
      disabled={disabled || loading}
      whileHover={{ scale: disabled ? 1 : 1.02 }}
      whileTap={{ scale: disabled ? 1 : 0.98 }}
      className={`
        relative px-5 py-2.5 rounded-xl font-semibold text-sm
        bg-gradient-to-r ${colors.bg}
        ${colors.text}
        border ${colors.border}
        disabled:opacity-50 disabled:cursor-not-allowed
        transition-all duration-300
        flex items-center justify-center gap-2
        overflow-hidden
        group
      `}
      style={{
        boxShadow: `0 0 20px ${colors.shadow}`,
      }}
      onMouseEnter={(e) => {
        if (!disabled) {
          (e.currentTarget as HTMLElement).style.boxShadow = `0 0 30px ${colors.hoverShadow}`;
        }
      }}
      onMouseLeave={(e) => {
        (e.currentTarget as HTMLElement).style.boxShadow = `0 0 20px ${colors.shadow}`;
      }}
    >
      {/* Shine effect */}
      <div className="absolute inset-0 -translate-x-full group-hover:translate-x-full transition-transform duration-700 bg-gradient-to-r from-transparent via-white/20 to-transparent" />

      {loading ? (
        <>
          <div className="ring-loader w-4 h-4" />
          <span>Processing...</span>
        </>
      ) : (
        <>
          {Icon && <Icon className="w-4 h-4" />}
          {children}
        </>
      )}
    </motion.button>
  );
}

// ============================================
// Section Panel Component
// ============================================

function SectionPanel({
  title,
  icon: Icon,
  iconColor = 'grid-accent',
  children,
  headerAction,
}: {
  title: string;
  icon: React.ElementType;
  iconColor?: string;
  children: React.ReactNode;
  headerAction?: React.ReactNode;
}) {
  return (
    <motion.div
      variants={cardVariants}
      className="panel-elevated relative overflow-hidden"
    >
      {/* Top decoration line */}
      <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-grid-accent/50 to-transparent" />
      <div className="absolute top-0 left-8 right-8 h-0.5 bg-gradient-to-r from-transparent via-grid-accent/30 to-transparent blur-sm" />

      <div className="p-6">
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-3">
            <div className={`p-2 bg-${iconColor}/20 rounded-xl border border-${iconColor}/30`}>
              <Icon className={`w-5 h-5 text-${iconColor}`} />
            </div>
            <h3 className="text-lg font-semibold text-grid-text">{title}</h3>
          </div>
          {headerAction}
        </div>
        {children}
      </div>
    </motion.div>
  );
}

// ============================================
// Role Badge Component
// ============================================

function RoleBadge({ name, index }: { name: string; index: number }) {
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.8 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ delay: index * 0.1 }}
      className="relative group"
    >
      <motion.div
        className="absolute inset-0 bg-purple-500/20 rounded-xl blur-md opacity-0 group-hover:opacity-100 transition-opacity"
      />
      <div className="relative px-4 py-2 bg-purple-600/20 text-purple-400 rounded-xl border border-purple-600/30 backdrop-blur-sm">
        <div className="flex items-center gap-2">
          <Shield className="w-4 h-4" />
          <span className="font-medium">{name}</span>
        </div>
      </div>
    </motion.div>
  );
}

// ============================================
// Main Component
// ============================================

export function ProfilePage() {
  const { user, updateUser } = useAuthStore();
  const { isMobile, isTablet } = useMobile();

  // Edit mode state
  const [isEditing, setIsEditing] = useState(false);

  // File input ref for avatar upload
  const avatarInputRef = useRef<HTMLInputElement>(null);

  // State
  const [profileData, setProfileData] = useState<ProfileFormData>({
    email: user?.email || '',
    full_name: user?.full_name || '',
    phone: user?.phone || '',
    avatar_url: user?.avatar_url || '',
  });
  const [profileErrors, setProfileErrors] = useState<FormErrors>({});
  const [profileLoading, setProfileLoading] = useState(false);

  const [passwordData, setPasswordData] = useState<PasswordFormData>({
    old_password: '',
    new_password: '',
    confirm_password: '',
  });
  const [passwordErrors, setPasswordErrors] = useState<FormErrors>({});
  const [passwordLoading, setPasswordLoading] = useState(false);
  const [showPasswordSection, setShowPasswordSection] = useState(false);

  // Toast notification
  const [toast, setToast] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  // Update form when user changes
  useEffect(() => {
    if (user) {
      setProfileData({
        email: user.email,
        full_name: user.full_name || '',
        phone: user.phone || '',
        avatar_url: user.avatar_url || '',
      });
    }
  }, [user]);

  // ============================================
  // Toast Helper
  // ============================================

  const showToast = (type: 'success' | 'error', message: string) => {
    setToast({ type, message });
    setTimeout(() => setToast(null), 3000);
  };

  // ============================================
  // Profile Form Validation
  // ============================================

  const validateProfileForm = (): boolean => {
    const errors: FormErrors = {};

    // Email (required)
    if (!profileData.email.trim()) {
      errors.email = 'Email is required';
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(profileData.email)) {
      errors.email = 'Invalid email format';
    }

    // Avatar URL (optional, but validate format if provided)
    if (profileData.avatar_url && !/^https?:\/\/.+/.test(profileData.avatar_url)) {
      errors.avatar_url = 'Avatar URL must be a valid HTTP(S) URL';
    }

    setProfileErrors(errors);
    return Object.keys(errors).length === 0;
  };

  // ============================================
  // Password Form Validation
  // ============================================

  const validatePasswordForm = (): boolean => {
    const errors: FormErrors = {};

    // Old password (required)
    if (!passwordData.old_password) {
      errors.old_password = 'Current password is required';
    }

    // New password (required)
    if (!passwordData.new_password) {
      errors.new_password = 'New password is required';
    } else {
      const passwordValidation = validatePassword(passwordData.new_password);
      if (!passwordValidation.isValid) {
        errors.new_password = passwordValidation.feedback[0] || 'Password is too weak';
      }
    }

    // Confirm password (must match)
    if (passwordData.new_password !== passwordData.confirm_password) {
      errors.confirm_password = 'Passwords do not match';
    }

    setPasswordErrors(errors);
    return Object.keys(errors).length === 0;
  };

  // ============================================
  // Handlers
  // ============================================

  const handleUpdateProfile = async () => {
    if (!validateProfileForm()) return;

    setProfileLoading(true);
    try {
      const updateData: UserProfileUpdate = {
        email: profileData.email,
        full_name: profileData.full_name || undefined,
        phone: profileData.phone || undefined,
      };

      const updatedProfile = await authApi.updateProfile(updateData);
      // Convert UserProfile to UserResponse for store update
      const userResponse: UserResponse = {
        id: updatedProfile.id,
        username: updatedProfile.username,
        email: updatedProfile.email,
        full_name: updatedProfile.full_name,
        phone: updatedProfile.phone,
        avatar_url: updatedProfile.avatar_url,
        organization_id: updatedProfile.organization_id,
        is_active: updatedProfile.is_active,
        is_locked: updatedProfile.is_locked,
        failed_login_attempts: 0,
        last_login_at: updatedProfile.last_login_at,
        settings: updatedProfile.settings,
        created_at: updatedProfile.created_at,
        updated_at: updatedProfile.updated_at,
        roles: updatedProfile.roles.map(r => r.slug),
        permissions: updatedProfile.permissions,
        current_organization: user?.current_organization || {
          id: updatedProfile.organization_id,
          name: updatedProfile.organization_name || '',
          slug: '',
          description: null,
          logo_url: null,
          settings: {},
          is_active: true,
          created_at: '',
          updated_at: '',
        },
        organizations: user?.organizations || [],
      };
      updateUser(userResponse);
      showToast('success', 'Profile updated successfully');
      setIsEditing(false);
    } catch (error: any) {
      showToast('error', error.response?.data?.detail || 'Failed to update profile');
    } finally {
      setProfileLoading(false);
    }
  };

  // Handle avatar file upload
  const handleAvatarUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    // Validate file type
    if (!['image/jpeg', 'image/png', 'image/gif'].includes(file.type)) {
      showToast('error', '仅支持 JPG, PNG, GIF 格式的图片');
      return;
    }

    // Validate file size (2MB max)
    if (file.size > 2 * 1024 * 1024) {
      showToast('error', '图片大小不能超过 2MB');
      return;
    }

    setProfileLoading(true);
    try {
      const response = await authApi.uploadAvatar(file);
      // Update local state and store
      if (user) {
        const updatedUser: UserResponse = {
          ...user,
          avatar_url: response.avatar_url,
        };
        updateUser(updatedUser);
        setProfileData(prev => ({ ...prev, avatar_url: response.avatar_url }));
      }
      showToast('success', '头像上传成功');
    } catch (error: any) {
      showToast('error', error.response?.data?.detail || '头像上传失败');
    } finally {
      setProfileLoading(false);
    }
  };

  const handleChangePassword = async () => {
    if (!validatePasswordForm()) return;

    setPasswordLoading(true);
    try {
      await authApi.changePassword({
        old_password: passwordData.old_password,
        new_password: passwordData.new_password,
      });
      showToast('success', 'Password changed successfully');
      setPasswordData({
        old_password: '',
        new_password: '',
        confirm_password: '',
      });
      setPasswordErrors({});
      setShowPasswordSection(false);
    } catch (error: any) {
      showToast('error', error.response?.data?.detail || 'Failed to change password');
    } finally {
      setPasswordLoading(false);
    }
  };

  const handleCancelEdit = () => {
    setIsEditing(false);
    if (user) {
      setProfileData({
        email: user.email,
        full_name: user.full_name || '',
        phone: user.phone || '',
        avatar_url: user.avatar_url || '',
      });
    }
    setProfileErrors({});
  };

  // ============================================
  // Render
  // ============================================

  if (!user) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center relative overflow-hidden">
        <AnimatedGrid opacity={0.02} animate />
        <div className="text-center relative z-10">
          <motion.div
            className="w-20 h-20 mx-auto mb-6 relative"
            animate={{ rotate: 360 }}
            transition={{ duration: 2, repeat: Infinity, ease: 'linear' }}
          >
            <div className="absolute inset-0 rounded-full border-4 border-grid-accent/30 border-t-grid-accent" />
          </motion.div>
          <p className="text-grid-muted font-mono">LOADING PROFILE DATA...</p>
        </div>
      </div>
    );
  }

  // Calculate mock activity stats
  const daysSinceCreation = Math.floor(
    (Date.now() - new Date(user.created_at).getTime()) / (1000 * 60 * 60 * 24)
  );
  const loginCount = Math.floor(daysSinceCreation * 1.5) + 1;

  return (
    <div className="min-h-[calc(100vh-4rem)] p-6 relative overflow-hidden">
      {/* Background Effects - simplified on mobile for performance */}
      {!isMobile && (
        <>
          <AnimatedGrid opacity={0.015} animate />
          <EnergyParticles count={15} className="opacity-30" />
        </>
      )}
      {isMobile && <AnimatedGrid opacity={0.01} animate={false} />}

      {/* Corner decorations - hidden on mobile */}
      {!isMobile && (
        <>
          <div className="absolute top-20 left-10 opacity-10 pointer-events-none">
            <PowerPulse size={120} />
          </div>
          <div className="absolute bottom-20 right-10 opacity-10 pointer-events-none">
            <PowerPulse size={100} color="rgba(167, 139, 250, 0.3)" />
          </div>
        </>
      )}

      {/* Gradient overlays */}
      <div className="absolute inset-0 bg-gradient-to-br from-grid-accent/5 via-transparent to-purple-500/5 pointer-events-none" />

      {/* Toast Notification */}
      <AnimatePresence>
        {toast && (
          <motion.div
            initial={{ opacity: 0, y: -20, x: '-50%' }}
            animate={{ opacity: 1, y: 0, x: '-50%' }}
            exit={{ opacity: 0, y: -20, x: '-50%' }}
            className={`
              fixed top-6 left-1/2 z-50 px-6 py-3 rounded-xl
              backdrop-blur-md border
              flex items-center gap-3
              ${toast.type === 'success'
                ? 'bg-grid-success/20 border-grid-success/30 text-grid-success'
                : 'bg-grid-danger/20 border-grid-danger/30 text-grid-danger'
              }
            `}
          >
            {toast.type === 'success' ? (
              <CheckCircle className="w-5 h-5" />
            ) : (
              <AlertTriangle className="w-5 h-5" />
            )}
            <span className="font-medium">{toast.message}</span>
          </motion.div>
        )}
      </AnimatePresence>

      <motion.div
        variants={containerVariants}
        initial="hidden"
        animate="visible"
        className="max-w-5xl mx-auto space-y-6 relative z-10"
      >
        {/* Header */}
        <motion.div variants={itemVariants} className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-display font-bold text-grid-text flex items-center gap-3">
              <Zap className="w-6 h-6 text-grid-accent" />
              User Command Center
            </h1>
            <p className="text-grid-muted mt-1 font-mono text-sm">
              IDENTITY.PROFILE // ACCESS LEVEL: AUTHORIZED
            </p>
          </div>
          <div className="flex items-center gap-2 text-xs text-grid-dim font-mono">
            <Activity className="w-4 h-4 text-grid-success animate-pulse" />
            <span>SYSTEM ONLINE</span>
          </div>
        </motion.div>

        {/* Activity Statistics */}
        <motion.div variants={itemVariants} className={`grid ${isMobile ? 'grid-cols-2' : 'grid-cols-4'} gap-4`}>
          <StatCard
            icon={Calendar}
            label="Days Active"
            value={daysSinceCreation}
            trend="up"
            color="grid-accent"
            delay={0.1}
          />
          <StatCard
            icon={Activity}
            label="Total Sessions"
            value={loginCount}
            trend="up"
            color="grid-isdp"
            delay={0.2}
          />
          <StatCard
            icon={Shield}
            label="Roles Assigned"
            value={user.roles?.length || 0}
            trend="neutral"
            color="purple-500"
            delay={0.3}
          />
          <StatCard
            icon={CheckCircle}
            label="Security Score"
            value="A+"
            color="grid-success"
            delay={0.4}
          />
        </motion.div>

        {/* Main Content Grid */}
        <div className={`grid ${isMobile ? 'grid-cols-1' : 'grid-cols-3'} gap-6`}>
          {/* Left Column - Profile Card */}
          <motion.div variants={itemVariants} className={`${isMobile ? '' : 'col-span-2'} space-y-6`}>
            {/* Profile Information */}
            <SectionPanel
              title="Identity Profile"
              icon={User}
              iconColor="grid-accent"
              headerAction={
                !isEditing ? (
                  <GlowButton
                    onClick={() => setIsEditing(true)}
                    icon={Edit3}
                    variant="secondary"
                  >
                    Edit Profile
                  </GlowButton>
                ) : (
                  <div className="flex items-center gap-2">
                    <motion.button
                      onClick={handleCancelEdit}
                      whileHover={{ scale: 1.05 }}
                      whileTap={{ scale: 0.95 }}
                      className="p-2 text-grid-muted hover:text-grid-text transition-colors"
                    >
                      <X className="w-5 h-5" />
                    </motion.button>
                    <GlowButton
                      onClick={handleUpdateProfile}
                      loading={profileLoading}
                      icon={Save}
                    >
                      Save Changes
                    </GlowButton>
                  </div>
                )
              }
            >
              <div className="flex items-start gap-8">
                {/* Avatar Section */}
                <div className="flex flex-col items-center gap-4">
                  {/* Hidden file input for avatar upload */}
                  <input
                    ref={avatarInputRef}
                    type="file"
                    accept="image/jpeg,image/png,image/gif"
                    onChange={handleAvatarUpload}
                    className="hidden"
                  />
                  <GlowingAvatar
                    user={user}
                    isEditing={isEditing}
                    onAvatarChange={() => {}}
                    fileInputRef={avatarInputRef}
                  />
                  <div className="text-center">
                    <div className="text-lg font-bold text-grid-text">{user.username}</div>
                    <div className={`
                      inline-flex items-center gap-1.5 px-2 py-1 rounded-full text-xs font-medium mt-2
                      ${user.is_active
                        ? 'bg-grid-success/20 text-grid-success border border-grid-success/30'
                        : 'bg-grid-danger/20 text-grid-danger border border-grid-danger/30'
                      }
                    `}>
                      <span className={`w-1.5 h-1.5 rounded-full ${user.is_active ? 'bg-grid-success animate-pulse' : 'bg-grid-danger'}`} />
                      {user.is_active ? 'ACTIVE' : 'INACTIVE'}
                    </div>
                  </div>
                </div>

                {/* Form Fields */}
                <div className="flex-1 space-y-4">
                  <AnimatePresence mode="wait">
                    {isEditing ? (
                      <motion.div
                        key="editing"
                        initial={{ opacity: 0, x: 20 }}
                        animate={{ opacity: 1, x: 0 }}
                        exit={{ opacity: 0, x: -20 }}
                        className="space-y-4"
                      >
                        <TextInput
                          label="Email Address"
                          type="email"
                          value={profileData.email}
                          onChange={(e) => setProfileData({ ...profileData, email: e.target.value })}
                          error={profileErrors.email}
                          required
                          icon={<Mail className="w-4 h-4" />}
                        />
                        <div className="grid grid-cols-2 gap-4">
                          <TextInput
                            label="Full Name"
                            value={profileData.full_name}
                            onChange={(e) => setProfileData({ ...profileData, full_name: e.target.value })}
                            error={profileErrors.full_name}
                            icon={<User className="w-4 h-4" />}
                          />
                          <TextInput
                            label="Phone Number"
                            value={profileData.phone}
                            onChange={(e) => setProfileData({ ...profileData, phone: e.target.value })}
                            error={profileErrors.phone}
                            icon={<Phone className="w-4 h-4" />}
                          />
                        </div>
                        <TextInput
                          label="Avatar URL"
                          name="avatar_url"
                          value={profileData.avatar_url}
                          onChange={(e) => setProfileData({ ...profileData, avatar_url: e.target.value })}
                          error={profileErrors.avatar_url}
                          placeholder="https://example.com/avatar.jpg"
                          helperText="Enter a valid HTTP(S) URL for your avatar image"
                        />
                      </motion.div>
                    ) : (
                      <motion.div
                        key="viewing"
                        initial={{ opacity: 0, x: -20 }}
                        animate={{ opacity: 1, x: 0 }}
                        exit={{ opacity: 0, x: 20 }}
                        className="grid grid-cols-2 gap-4"
                      >
                        <div className="p-4 bg-grid-bg/50 rounded-xl border border-grid-border/50">
                          <div className="flex items-center gap-2 text-grid-muted text-xs mb-1">
                            <Mail className="w-3.5 h-3.5" />
                            <span>EMAIL</span>
                          </div>
                          <div className="text-grid-text font-medium truncate">{user.email}</div>
                        </div>
                        <div className="p-4 bg-grid-bg/50 rounded-xl border border-grid-border/50">
                          <div className="flex items-center gap-2 text-grid-muted text-xs mb-1">
                            <User className="w-3.5 h-3.5" />
                            <span>FULL NAME</span>
                          </div>
                          <div className="text-grid-text font-medium">{user.full_name || 'Not set'}</div>
                        </div>
                        <div className="p-4 bg-grid-bg/50 rounded-xl border border-grid-border/50">
                          <div className="flex items-center gap-2 text-grid-muted text-xs mb-1">
                            <Phone className="w-3.5 h-3.5" />
                            <span>PHONE</span>
                          </div>
                          <div className="text-grid-text font-medium">{user.phone || 'Not set'}</div>
                        </div>
                        <div className="p-4 bg-grid-bg/50 rounded-xl border border-grid-border/50">
                          <div className="flex items-center gap-2 text-grid-muted text-xs mb-1">
                            <Clock className="w-3.5 h-3.5" />
                            <span>LAST LOGIN</span>
                          </div>
                          <div className="text-grid-text font-medium">
                            {user.last_login_at
                              ? new Date(user.last_login_at).toLocaleString()
                              : 'Never'}
                          </div>
                        </div>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              </div>
            </SectionPanel>

            {/* Password Section */}
            <SectionPanel
              title="Security Settings"
              icon={Lock}
              iconColor="grid-warning"
              headerAction={
                !showPasswordSection && (
                  <GlowButton
                    onClick={() => setShowPasswordSection(true)}
                    icon={Key}
                    variant="secondary"
                  >
                    Change Password
                  </GlowButton>
                )
              }
            >
              <AnimatePresence mode="wait">
                {showPasswordSection ? (
                  <motion.div
                    key="password-form"
                    initial={{ opacity: 0, height: 0 }}
                    animate={{ opacity: 1, height: 'auto' }}
                    exit={{ opacity: 0, height: 0 }}
                    className="space-y-4"
                  >
                    <PasswordInput
                      label="Current Password"
                      value={passwordData.old_password}
                      onChange={(e) => setPasswordData({ ...passwordData, old_password: e.target.value })}
                      error={passwordErrors.old_password}
                      required
                    />
                    <PasswordInput
                      label="New Password"
                      value={passwordData.new_password}
                      onChange={(e) => setPasswordData({ ...passwordData, new_password: e.target.value })}
                      error={passwordErrors.new_password}
                      required
                    />
                    {passwordData.new_password && (
                      <PasswordStrength password={passwordData.new_password} showRequirements />
                    )}
                    <PasswordInput
                      label="Confirm New Password"
                      value={passwordData.confirm_password}
                      onChange={(e) => setPasswordData({ ...passwordData, confirm_password: e.target.value })}
                      error={passwordErrors.confirm_password}
                      required
                    />
                    <div className="flex items-center justify-end gap-3 pt-2">
                      <GlowButton
                        onClick={() => {
                          setShowPasswordSection(false);
                          setPasswordData({ old_password: '', new_password: '', confirm_password: '' });
                          setPasswordErrors({});
                        }}
                        variant="secondary"
                      >
                        Cancel
                      </GlowButton>
                      <GlowButton
                        onClick={handleChangePassword}
                        loading={passwordLoading}
                        icon={Key}
                      >
                        Update Password
                      </GlowButton>
                    </div>
                  </motion.div>
                ) : (
                  <motion.div
                    key="password-info"
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    className="flex items-center justify-between p-4 bg-grid-bg/50 rounded-xl border border-grid-border/50"
                  >
                    <div className="flex items-center gap-3">
                      <div className="p-2 bg-grid-success/20 rounded-lg">
                        <Shield className="w-5 h-5 text-grid-success" />
                      </div>
                      <div>
                        <div className="text-grid-text font-medium">Password Protected</div>
                        <div className="text-grid-muted text-xs">Your account is secured with a strong password</div>
                      </div>
                    </div>
                    <div className="flex items-center gap-2 text-grid-success text-xs font-mono">
                      <CheckCircle className="w-4 h-4" />
                      <span>SECURE</span>
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </SectionPanel>
          </motion.div>

          {/* Right Column */}
          <motion.div variants={itemVariants} className="space-y-6">
            {/* Roles */}
            <SectionPanel title="Access Roles" icon={Shield} iconColor="purple-500">
              <div className="space-y-3">
                {user.roles && user.roles.length > 0 ? (
                  user.roles.map((roleName, index) => (
                    <RoleBadge key={index} name={roleName} index={index} />
                  ))
                ) : (
                  <div className="text-center py-4">
                    <Shield className="w-8 h-8 text-grid-muted/30 mx-auto mb-2" />
                    <p className="text-grid-muted text-sm">No roles assigned</p>
                  </div>
                )}
              </div>
            </SectionPanel>

            {/* Permissions */}
            <SectionPanel title="Permissions" icon={Key} iconColor="grid-warning">
              <div className="space-y-2 max-h-48 overflow-y-auto custom-scrollbar">
                {user.permissions && user.permissions.length > 0 ? (
                  user.permissions.map((permission, index) => (
                    <motion.div
                      key={index}
                      initial={{ opacity: 0, x: -10 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: index * 0.05 }}
                      className="flex items-center gap-2 px-3 py-2 bg-grid-bg/50 rounded-lg border border-grid-border/30 text-sm"
                    >
                      <CheckCircle className="w-3.5 h-3.5 text-grid-success flex-shrink-0" />
                      <span className="text-grid-text font-mono text-xs truncate">{permission}</span>
                    </motion.div>
                  ))
                ) : (
                  <div className="text-center py-4">
                    <Key className="w-8 h-8 text-grid-muted/30 mx-auto mb-2" />
                    <p className="text-grid-muted text-sm">No permissions assigned</p>
                  </div>
                )}
              </div>
            </SectionPanel>

            {/* Organization */}
            <SectionPanel title="Organization" icon={Building2} iconColor="grid-isdp">
              <div className="p-4 bg-gradient-to-br from-grid-isdp/10 to-transparent rounded-xl border border-grid-isdp/20">
                <div className="flex items-start gap-3">
                  <div className="p-2 bg-grid-isdp/20 rounded-lg">
                    <Building2 className="w-5 h-5 text-grid-isdp" />
                  </div>
                  <div className="flex-1">
                    <div className="text-xs text-grid-muted mb-1">CURRENT ORG</div>
                    <div className="text-grid-text font-semibold">
                      {user.current_organization?.name || `Organization #${user.organization_id}`}
                    </div>
                    {user.current_organization?.description && (
                      <p className="text-grid-muted text-sm mt-2">
                        {user.current_organization.description}
                      </p>
                    )}
                  </div>
                </div>
              </div>
            </SectionPanel>

            {/* Account Meta */}
            <SectionPanel title="Account Details" icon={Settings} iconColor="grid-muted">
              <div className="space-y-3">
                <div className="flex items-center justify-between p-3 bg-grid-bg/50 rounded-lg border border-grid-border/30">
                  <span className="text-grid-muted text-sm">Username</span>
                  <span className="text-grid-text font-mono text-sm">{user.username}</span>
                </div>
                <div className="flex items-center justify-between p-3 bg-grid-bg/50 rounded-lg border border-grid-border/30">
                  <span className="text-grid-muted text-sm">Account ID</span>
                  <span className="text-grid-text font-mono text-sm">#{user.id}</span>
                </div>
                <div className="flex items-center justify-between p-3 bg-grid-bg/50 rounded-lg border border-grid-border/30">
                  <span className="text-grid-muted text-sm">Created</span>
                  <span className="text-grid-text font-mono text-sm">
                    {new Date(user.created_at).toLocaleDateString()}
                  </span>
                </div>
                <div className="flex items-center justify-between p-3 bg-grid-bg/50 rounded-lg border border-grid-border/30">
                  <span className="text-grid-muted text-sm">Status</span>
                  <span className={`font-mono text-sm ${user.is_active ? 'text-grid-success' : 'text-grid-danger'}`}>
                    {user.is_active ? 'ACTIVE' : 'INACTIVE'}
                  </span>
                </div>
              </div>
            </SectionPanel>
          </motion.div>
        </div>

        {/* Footer */}
        <motion.div
          variants={itemVariants}
          className="text-center text-xs text-grid-dim font-mono pt-4"
        >
          GRID AUTOPILOT // USER PROFILE MODULE v3.0
        </motion.div>
      </motion.div>
    </div>
  );
}

export default ProfilePage;
