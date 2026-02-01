/**
 * Authentication and User Management Types
 *
 * Complete type definitions for user management, roles, permissions, and organizations
 */

// ============================================
// User Types
// ============================================

export interface User {
  id: string;
  username: string;
  email: string;
  full_name: string | null;
  phone: string | null;
  avatar_url: string | null;
  organization_id: number;
  is_active: boolean;
  is_locked: boolean;
  failed_login_attempts: number;
  last_login_at: string | null;
  settings: Record<string, any>;
  created_at: string;
  updated_at: string;
  roles?: Role[];
  permissions?: string[];
}

export interface UserCreate {
  username: string;
  email: string;
  full_name?: string;
  phone?: string;
  password: string;
  organization_id: number;
  role_ids?: number[];
}

export interface UserUpdate {
  email?: string;
  full_name?: string;
  phone?: string;
  avatar_url?: string;
  role_ids?: number[];
  is_active?: boolean;
}

// ============================================
// Role and Permission Types
// ============================================

export interface Role {
  id: number;
  name: string;
  slug: string;
  description: string | null;
  organization_id: number;
  is_system: boolean;
  is_default: boolean;
  permissions: string[];
  user_count?: number;
  created_at: string;
  updated_at: string;
}

export interface RoleCreate {
  name: string;
  slug: string;
  description?: string;
  organization_id: number;
  permissions?: string[];
}

export interface RoleUpdate {
  name?: string;
  description?: string;
  permissions?: string[];
}

export interface Permission {
  id: number;
  resource: string;
  action: string;
  description: string | null;
  is_system: boolean;
}

export interface PermissionGroup {
  resource: string;
  permissions: Permission[];
}

// ============================================
// Organization Types
// ============================================

export interface Organization {
  id: number;
  name: string;
  slug: string;
  description: string | null;
  logo_url: string | null;
  settings: Record<string, any>;
  is_active: boolean;
  user_count?: number;
  created_at: string;
  updated_at: string;
}

export interface OrganizationCreate {
  name: string;
  slug: string;
  description?: string;
  logo_url?: string;
}

export interface OrganizationUpdate {
  name?: string;
  description?: string;
  logo_url?: string;
  is_active?: boolean;
}

// ============================================
// Audit Log Types
// ============================================

export interface AuditLog {
  id: number;
  user_id: string | null;
  user_name: string | null;
  organization_id: number;
  organization_name: string | null;
  action: string;
  resource_type: string | null;
  resource_id: string | null;
  old_values: Record<string, any> | null;
  new_values: Record<string, any> | null;
  ip_address: string | null;
  user_agent: string | null;
  status: 'success' | 'failure' | 'pending';
  error_message: string | null;
  created_at: string;
}

export interface AuditLogFilters {
  user_id?: string;
  action?: string;
  resource_type?: string;
  status?: 'success' | 'failure' | 'pending';
  start_date?: string;
  end_date?: string;
  page?: number;
  size?: number;
  [key: string]: string | number | boolean | undefined;
}

// ============================================
// Authentication Types
// ============================================

export interface LoginRequest {
  username: string;
  password: string;
  organization_slug?: string;
}

export interface RegisterRequest {
  username: string;
  email: string;
  password: string;
  full_name?: string;
  organization_slug?: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: UserResponse;
}

export interface UserResponse {
  id: string;
  username: string;
  email: string;
  full_name: string | null;
  phone: string | null;
  avatar_url: string | null;
  organization_id: number;
  is_active: boolean;
  is_locked: boolean;
  failed_login_attempts: number;
  last_login_at: string | null;
  settings: Record<string, any>;
  created_at: string;
  updated_at: string;
  roles: string[]; // Role slugs
  permissions: string[]; // Permission strings
  current_organization: Organization;
  organizations: Organization[];
}

export interface RefreshTokenRequest {
  refresh_token: string;
}

export interface ChangePasswordRequest {
  old_password: string;
  new_password: string;
}

// ============================================
// Pagination Types
// ============================================

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  total_pages: number;
}

export interface PaginationParams {
  page?: number;
  size?: number;
  search?: string;
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
  [key: string]: string | number | boolean | undefined;
}

// ============================================
// Auth Store State
// ============================================

export interface AuthState {
  // Authentication state
  user: UserResponse | null;
  accessToken: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;

  // Organization state
  currentOrganization: Organization | null;
  organizations: Organization[];

  // Actions
  login: (credentials: LoginRequest) => Promise<void>;
  register: (data: RegisterRequest) => Promise<void>;
  logout: () => Promise<void>;
  refreshAccessToken: () => Promise<void>;
  switchOrganization: (orgId: number) => Promise<void>;
  updateUser: (user: UserResponse) => void;
  setError: (error: string | null) => void;
  clearError: () => void;

  // Utility methods
  hasPermission: (permission: string) => boolean;
  hasAnyPermission: (permissions: string[]) => boolean;
  hasAllPermissions: (permissions: string[]) => boolean;
  hasRole: (role: string) => boolean;
}

// ============================================
// Form Validation Types
// ============================================

export interface ValidationError {
  field: string;
  message: string;
}

export interface FormErrors {
  [key: string]: string;
}

// ============================================
// Password Validation
// ============================================

export interface PasswordStrength {
  score: number; // 0-4
  label: 'weak' | 'fair' | 'good' | 'strong' | 'very-strong';
  hasUppercase: boolean;
  hasLowercase: boolean;
  hasNumber: boolean;
  hasSpecialChar: boolean;
  minLength: boolean;
}

// ============================================
// User Profile Types
// ============================================

export interface UserProfile {
  id: string;
  username: string;
  email: string;
  full_name: string | null;
  phone: string | null;
  avatar_url: string | null;
  settings: Record<string, any>;
  organization_id: number;
  organization_name: string | null;
  is_active: boolean;
  is_locked: boolean;
  last_login_at: string | null;
  created_at: string;
  updated_at: string;
  roles: Role[];
  permissions: string[];
}

export interface UserProfileUpdate {
  full_name?: string;
  phone?: string;
  email?: string;
  settings?: Record<string, any>;
}

export interface AvatarUploadResponse {
  avatar_url: string;
  message: string;
}
