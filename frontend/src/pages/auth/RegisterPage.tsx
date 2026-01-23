/**
 * Register Page
 *
 * User registration page with username, email, password form
 */

import { useState, FormEvent } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { UserPlus, AlertCircle, CheckCircle } from 'lucide-react';
import { useAuthStore } from '../../stores/authStore';
import { TextInput, PasswordInput } from '../../components/ui/FormInput';
import type { PasswordStrength } from '../../types/auth';

// Password strength labels in Chinese
const strengthLabels: Record<PasswordStrength['label'], string> = {
  'weak': '弱',
  'fair': '一般',
  'good': '良好',
  'strong': '强',
  'very-strong': '非常强',
};

// Password strength checker
function checkPasswordStrength(password: string): PasswordStrength {
  const hasUppercase = /[A-Z]/.test(password);
  const hasLowercase = /[a-z]/.test(password);
  const hasNumber = /[0-9]/.test(password);
  const hasSpecialChar = /[!@#$%^&*()_+\-=\[\]{}|;:,.<>?]/.test(password);
  const minLength = password.length >= 8;

  let score = 0;
  if (hasUppercase) score++;
  if (hasLowercase) score++;
  if (hasNumber) score++;
  if (hasSpecialChar) score++;
  if (minLength) score++;

  let label: PasswordStrength['label'] = 'weak';
  if (score >= 5) label = 'very-strong';
  else if (score >= 4) label = 'strong';
  else if (score >= 3) label = 'good';
  else if (score >= 2) label = 'fair';

  return {
    score,
    label,
    hasUppercase,
    hasLowercase,
    hasNumber,
    hasSpecialChar,
    minLength,
  };
}

export function RegisterPage() {
  const navigate = useNavigate();
  const register = useAuthStore((state) => state.register);
  const error = useAuthStore((state) => state.error);
  const isLoading = useAuthStore((state) => state.isLoading);

  const [formData, setFormData] = useState({
    username: '',
    email: '',
    password: '',
    confirmPassword: '',
    fullName: '',
  });

  const [formErrors, setFormErrors] = useState<Record<string, string>>({});
  const [passwordStrength, setPasswordStrength] = useState<PasswordStrength | null>(null);

  const handlePasswordChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const password = e.target.value;
    setFormData({ ...formData, password });
    setPasswordStrength(password ? checkPasswordStrength(password) : null);
  };

  const validate = () => {
    const errors: Record<string, string> = {};

    if (!formData.username.trim()) {
      errors.username = '请输入用户名';
    } else if (!/^[a-zA-Z0-9_-]+$/.test(formData.username)) {
      errors.username = '用户名只能包含字母、数字、下划线和连字符';
    } else if (formData.username.length < 3) {
      errors.username = '用户名至少需要3个字符';
    }

    if (!formData.email.trim()) {
      errors.email = '请输入邮箱地址';
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email)) {
      errors.email = '请输入有效的邮箱地址';
    }

    if (!formData.password) {
      errors.password = '请输入密码';
    } else if (passwordStrength && passwordStrength.score < 4) {
      errors.password = '密码强度不够';
    }

    if (!formData.confirmPassword) {
      errors.confirmPassword = '请确认密码';
    } else if (formData.password !== formData.confirmPassword) {
      errors.confirmPassword = '两次输入的密码不一致';
    }

    setFormErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();

    if (!validate()) return;

    try {
      await register({
        username: formData.username,
        email: formData.email,
        password: formData.password,
        full_name: formData.fullName || undefined,
      });

      // Redirect to home page after successful registration
      navigate('/', { replace: true });
    } catch (error) {
      // Error is handled by authStore
      console.error('Registration failed:', error);
    }
  };

  const PasswordRequirement = ({ met, text }: { met: boolean; text: string }) => (
    <div className={`flex items-center gap-2 text-xs ${met ? 'text-green-400' : 'text-gray-500'}`}>
      {met ? (
        <CheckCircle className="w-3 h-3" />
      ) : (
        <div className="w-3 h-3 rounded-full border border-gray-500" />
      )}
      {text}
    </div>
  );

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 px-4 py-8">
      <div className="w-full max-w-md">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 bg-blue-600 rounded-full mb-4">
            <UserPlus className="w-8 h-8 text-white" />
          </div>
          <h1 className="text-3xl font-bold text-white mb-2">
            创建账户
          </h1>
          <p className="text-gray-400">
            加入电网自主巡航系统
          </p>
        </div>

        {/* Register Form */}
        <div className="bg-gray-800 rounded-lg shadow-xl border border-gray-700 p-8">
          <form onSubmit={handleSubmit} className="space-y-5">
            {/* Global Error */}
            {error && (
              <div className="flex items-start gap-2 p-4 bg-red-500/10 border border-red-500/50 rounded-lg">
                <AlertCircle className="w-5 h-5 text-red-500 flex-shrink-0 mt-0.5" />
                <div className="flex-1">
                  <p className="text-sm text-red-500 font-medium">注册失败</p>
                  <p className="text-sm text-red-400 mt-1">{error}</p>
                </div>
              </div>
            )}

            {/* Username */}
            <TextInput
              label="用户名"
              name="username"
              value={formData.username}
              onChange={(e) => setFormData({ ...formData, username: e.target.value })}
              error={formErrors.username}
              required
              disabled={isLoading}
              placeholder="请输入用户名"
              autoComplete="username"
              autoFocus
            />

            {/* Email */}
            <TextInput
              label="邮箱"
              name="email"
              type="email"
              value={formData.email}
              onChange={(e) => setFormData({ ...formData, email: e.target.value })}
              error={formErrors.email}
              required
              disabled={isLoading}
              placeholder="请输入邮箱地址"
              autoComplete="email"
            />

            {/* Full Name (Optional) */}
            <TextInput
              label="姓名"
              name="fullName"
              value={formData.fullName}
              onChange={(e) => setFormData({ ...formData, fullName: e.target.value })}
              disabled={isLoading}
              placeholder="请输入姓名（可选）"
              autoComplete="name"
            />

            {/* Password */}
            <div className="space-y-2">
              <PasswordInput
                label="密码"
                name="password"
                value={formData.password}
                onChange={handlePasswordChange}
                error={formErrors.password}
                required
                disabled={isLoading}
                placeholder="请输入密码"
                autoComplete="new-password"
              />

              {/* Password Requirements */}
              {formData.password && passwordStrength && (
                <div className="p-3 bg-gray-900 rounded-lg space-y-1.5">
                  <div className="flex items-center gap-2 mb-2">
                    <div className="flex-1 h-1.5 bg-gray-700 rounded-full overflow-hidden">
                      <div
                        className={`h-full transition-all duration-300 ${
                          passwordStrength.label === 'very-strong' ? 'w-full bg-green-500' :
                          passwordStrength.label === 'strong' ? 'w-4/5 bg-blue-500' :
                          passwordStrength.label === 'good' ? 'w-3/5 bg-yellow-500' :
                          passwordStrength.label === 'fair' ? 'w-2/5 bg-orange-500' :
                          'w-1/5 bg-red-500'
                        }`}
                      />
                    </div>
                    <span className={`text-xs font-medium ${
                      passwordStrength.label === 'very-strong' ? 'text-green-400' :
                      passwordStrength.label === 'strong' ? 'text-blue-400' :
                      passwordStrength.label === 'good' ? 'text-yellow-400' :
                      passwordStrength.label === 'fair' ? 'text-orange-400' :
                      'text-red-400'
                    }`}>
                      {strengthLabels[passwordStrength.label]}
                    </span>
                  </div>
                  <PasswordRequirement met={passwordStrength.minLength} text="至少8个字符" />
                  <PasswordRequirement met={passwordStrength.hasUppercase} text="包含大写字母" />
                  <PasswordRequirement met={passwordStrength.hasLowercase} text="包含小写字母" />
                  <PasswordRequirement met={passwordStrength.hasNumber} text="包含数字" />
                  <PasswordRequirement met={passwordStrength.hasSpecialChar} text="包含特殊字符" />
                </div>
              )}
            </div>

            {/* Confirm Password */}
            <PasswordInput
              label="确认密码"
              name="confirmPassword"
              value={formData.confirmPassword}
              onChange={(e) => setFormData({ ...formData, confirmPassword: e.target.value })}
              error={formErrors.confirmPassword}
              required
              disabled={isLoading}
              placeholder="请再次输入密码"
              autoComplete="new-password"
            />

            {/* Submit Button */}
            <button
              type="submit"
              disabled={isLoading}
              className="w-full py-3 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
            >
              {isLoading ? (
                <>
                  <span className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  注册中...
                </>
              ) : (
                <>
                  <UserPlus className="w-5 h-5" />
                  注册
                </>
              )}
            </button>
          </form>

          {/* Footer Links */}
          <div className="mt-6 text-center">
            <p className="text-sm text-gray-400">
              已有账户？{' '}
              <Link
                to="/login"
                className="text-blue-400 hover:text-blue-300 transition-colors font-medium"
              >
                立即登录
              </Link>
            </p>
          </div>
        </div>

        {/* Copyright */}
        <p className="text-center text-sm text-gray-500 mt-8">
          © {new Date().getFullYear()} 电网自主巡航系统 版权所有
        </p>
      </div>
    </div>
  );
}

// Default export for lazy loading
export default RegisterPage;
