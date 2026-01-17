/**
 * ProfilePage - User Profile Management
 *
 * Features:
 * - View/edit personal information
 * - Change password
 * - View assigned roles
 * - View organization membership
 */

import { useState, useEffect } from 'react';
import { User, Mail, Phone, Building2, Shield, Key, Save } from 'lucide-react';
import { userApi } from '../../api/userApi';
import { authApi } from '../../api/authApi';
import type { UserUpdate, UserResponse } from '../../types/auth';
import { TextInput, PasswordInput } from '../../components/ui/FormInput';
import { PasswordStrength } from '../../components/auth/PasswordStrength';
import { validatePassword } from '../../utils/passwordStrength';
import { useAuthStore } from '../../stores/authStore';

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
// Main Component
// ============================================

export function ProfilePage() {
  const { user, updateUser } = useAuthStore();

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
      const updateData: UserUpdate = {
        email: profileData.email,
        full_name: profileData.full_name || undefined,
        phone: profileData.phone || undefined,
        avatar_url: profileData.avatar_url || undefined,
      };

      const updatedUser = await userApi.updateProfile(updateData);
      // Convert User to UserResponse if needed
      const userResponse: UserResponse = {
        ...updatedUser,
        roles: user?.roles || [],
        permissions: user?.permissions || [],
        current_organization: user?.current_organization || {
          id: updatedUser.organization_id,
          name: '',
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
    } catch (error: any) {
      showToast('error', error.response?.data?.detail || 'Failed to update profile');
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
    } catch (error: any) {
      showToast('error', error.response?.data?.detail || 'Failed to change password');
    } finally {
      setPasswordLoading(false);
    }
  };

  // ============================================
  // Render
  // ============================================

  if (!user) {
    return (
      <div className="flex items-center justify-center h-[60vh]">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-gray-400">Loading profile...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6 max-w-4xl mx-auto">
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
      <div>
        <h1 className="text-2xl font-bold text-white">My Profile</h1>
        <p className="text-gray-400 mt-1">Manage your personal information and settings</p>
      </div>

      {/* Profile Card */}
      <div className="bg-gray-900 rounded-lg border border-gray-800 p-6 space-y-6">
        <div className="flex items-center gap-4">
          {user.avatar_url ? (
            <img src={user.avatar_url} alt={user.username} className="w-20 h-20 rounded-full" />
          ) : (
            <div className="w-20 h-20 rounded-full bg-blue-600 flex items-center justify-center text-white text-2xl font-bold">
              {user.username.charAt(0).toUpperCase()}
            </div>
          )}
          <div>
            <h2 className="text-xl font-semibold text-white">{user.username}</h2>
            <p className="text-gray-400">{user.email}</p>
            <div className="flex items-center gap-2 mt-1">
              <span className={`
                px-2 py-0.5 text-xs rounded font-medium
                ${user.is_active
                  ? 'bg-green-600/20 text-green-400'
                  : 'bg-gray-600/20 text-gray-400'
                }
              `}>
                {user.is_active ? 'Active' : 'Inactive'}
              </span>
            </div>
          </div>
        </div>

        <div className="border-t border-gray-800 pt-6">
          <h3 className="text-lg font-semibold text-white mb-4">Basic Information</h3>
          <div className="space-y-4">
            <TextInput
              label="Email"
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
                label="Phone"
                value={profileData.phone}
                onChange={(e) => setProfileData({ ...profileData, phone: e.target.value })}
                error={profileErrors.phone}
                icon={<Phone className="w-4 h-4" />}
              />
            </div>
            <TextInput
              label="Avatar URL"
              value={profileData.avatar_url}
              onChange={(e) => setProfileData({ ...profileData, avatar_url: e.target.value })}
              error={profileErrors.avatar_url}
              placeholder="https://example.com/avatar.jpg"
              helperText="Optional - HTTP(S) URL to your avatar image"
            />
            <div className="flex justify-end">
              <button
                onClick={handleUpdateProfile}
                disabled={profileLoading}
                className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {profileLoading ? (
                  <>
                    <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
                    Saving...
                  </>
                ) : (
                  <>
                    <Save className="w-4 h-4" />
                    Save Changes
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Change Password Card */}
      <div className="bg-gray-900 rounded-lg border border-gray-800 p-6 space-y-6">
        <div className="flex items-center gap-2">
          <Key className="w-5 h-5 text-blue-400" />
          <h3 className="text-lg font-semibold text-white">Change Password</h3>
        </div>
        <div className="space-y-4">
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
          <div className="flex justify-end">
            <button
              onClick={handleChangePassword}
              disabled={passwordLoading}
              className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {passwordLoading ? (
                <>
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
                  Updating...
                </>
              ) : (
                <>
                  <Key className="w-4 h-4" />
                  Change Password
                </>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Roles Card */}
      <div className="bg-gray-900 rounded-lg border border-gray-800 p-6 space-y-4">
        <div className="flex items-center gap-2">
          <Shield className="w-5 h-5 text-purple-400" />
          <h3 className="text-lg font-semibold text-white">Assigned Roles</h3>
        </div>
        <div className="flex flex-wrap gap-2">
          {user.roles && user.roles.length > 0 ? (
            user.roles.map((roleName, index) => (
              <div key={index} className="px-3 py-2 bg-purple-600/20 text-purple-400 rounded-lg border border-purple-600/30">
                <div className="font-medium">{roleName}</div>
              </div>
            ))
          ) : (
            <p className="text-gray-400">No roles assigned</p>
          )}
        </div>
      </div>

      {/* Organization Card */}
      <div className="bg-gray-900 rounded-lg border border-gray-800 p-6 space-y-4">
        <div className="flex items-center gap-2">
          <Building2 className="w-5 h-5 text-blue-400" />
          <h3 className="text-lg font-semibold text-white">Organization</h3>
        </div>
        <div className="p-4 bg-gray-800 rounded-lg">
          <div className="text-sm text-gray-400">Current Organization</div>
          <div className="text-lg font-medium text-white mt-1">
            {user.current_organization?.name || `Organization #${user.organization_id}`}
          </div>
          {user.current_organization?.description && (
            <div className="text-sm text-gray-400 mt-1">{user.current_organization.description}</div>
          )}
        </div>
      </div>

      {/* Account Info */}
      <div className="bg-gray-900 rounded-lg border border-gray-800 p-6 space-y-3">
        <h3 className="text-lg font-semibold text-white mb-4">Account Information</h3>
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <div className="text-gray-400">Username</div>
            <div className="text-white font-medium">{user.username}</div>
          </div>
          <div>
            <div className="text-gray-400">Account Status</div>
            <div className="text-white font-medium">
              {user.is_active ? 'Active' : 'Inactive'}
            </div>
          </div>
          <div>
            <div className="text-gray-400">Last Login</div>
            <div className="text-white font-medium">
              {user.last_login_at ? new Date(user.last_login_at).toLocaleString() : 'Never'}
            </div>
          </div>
          <div>
            <div className="text-gray-400">Account Created</div>
            <div className="text-white font-medium">
              {new Date(user.created_at).toLocaleDateString()}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default ProfilePage;
