/**
 * Register Page - Grid AutoPilot Command Center
 *
 * User registration page with futuristic sci-fi design
 * Features: Neural network background, energy particles, electric glow effects
 * Design System: Electric Control Room v3.0
 */

import { useState, FormEvent, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { UserPlus, AlertCircle, CheckCircle, Shield, Activity, ChevronRight } from 'lucide-react';
import { useMobile } from '../../hooks/useMobile';
import { useAuthStore } from '../../stores/authStore';
import { TextInput, PasswordInput } from '../../components/ui/FormInput';
import {
  AnimatedGrid,
  EnergyParticles,
  ScanLine,
  NeuralNetwork,
  PowerPulse,
} from '../../components/effects';
import type { PasswordStrength } from '../../types/auth';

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
    transition: { type: 'spring', stiffness: 100 },
  },
};

const logoVariants = {
  hidden: { scale: 0.8, opacity: 0 },
  visible: {
    scale: 1,
    opacity: 1,
    transition: {
      type: 'spring',
      stiffness: 200,
      damping: 15,
    },
  },
};

// ============================================
// Password Strength Configuration
// ============================================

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
  const hasSpecialChar = /[!@#$%^&*()_+\-=[\]{}|;:,.<>?]/.test(password);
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

// ============================================
// Status Indicators Component
// ============================================

function SystemStatus() {
  const [time, setTime] = useState(new Date());

  useEffect(() => {
    const timer = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  return (
    <motion.div
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: 0.5 }}
      className="absolute top-6 left-6 flex flex-col gap-2"
    >
      <div className="flex items-center gap-2 text-xs text-grid-muted font-mono">
        <span className="w-2 h-2 rounded-full bg-grid-success status-pulse-neural" />
        <span>SYSTEM ONLINE</span>
      </div>
      <div className="text-xs text-grid-dim font-mono">
        {time.toLocaleTimeString('zh-CN', { hour12: false })}
      </div>
    </motion.div>
  );
}

// ============================================
// Platform Stats Component
// ============================================

function PlatformStats() {
  const stats = [
    { label: 'GMCP', value: '8/8', color: 'text-grid-gmcp' },
    { label: 'ISDP', value: '8/8', color: 'text-grid-isdp' },
    { label: 'FCDS', value: '6/6', color: 'text-grid-fcds' },
  ];

  return (
    <motion.div
      initial={{ opacity: 0, x: 20 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: 0.6 }}
      className="absolute top-6 right-6 flex flex-col gap-2"
    >
      {stats.map((stat, i) => (
        <motion.div
          key={stat.label}
          initial={{ opacity: 0, x: 10 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.7 + i * 0.1 }}
          className="flex items-center gap-3 text-xs font-mono"
        >
          <span className={`${stat.color}`}>{stat.label}</span>
          <span className="text-grid-text">{stat.value}</span>
          <Activity className={`w-3 h-3 ${stat.color} opacity-50`} />
        </motion.div>
      ))}
    </motion.div>
  );
}

// ============================================
// Password Requirement Component
// ============================================

function PasswordRequirement({ met, text }: { met: boolean; text: string }) {
  return (
    <motion.div
      initial={{ opacity: 0, x: -10 }}
      animate={{ opacity: 1, x: 0 }}
      className={`flex items-center gap-2 text-xs ${met ? 'text-grid-success' : 'text-grid-dim'}`}
    >
      {met ? (
        <CheckCircle className="w-3 h-3" />
      ) : (
        <div className="w-3 h-3 rounded-full border border-grid-dim" />
      )}
      {text}
    </motion.div>
  );
}

// ============================================
// Password Strength Indicator Component
// ============================================

function PasswordStrengthIndicator({ strength }: { strength: PasswordStrength }) {
  const getStrengthColor = () => {
    switch (strength.label) {
      case 'very-strong': return 'bg-grid-success';
      case 'strong': return 'bg-grid-accent';
      case 'good': return 'bg-grid-warning';
      case 'fair': return 'bg-grid-warning';
      default: return 'bg-grid-danger';
    }
  };

  const getStrengthWidth = () => {
    switch (strength.label) {
      case 'very-strong': return 'w-full';
      case 'strong': return 'w-4/5';
      case 'good': return 'w-3/5';
      case 'fair': return 'w-2/5';
      default: return 'w-1/5';
    }
  };

  const getStrengthTextColor = () => {
    switch (strength.label) {
      case 'very-strong': return 'text-grid-success';
      case 'strong': return 'text-grid-accent';
      case 'good': return 'text-grid-warning';
      case 'fair': return 'text-grid-warning';
      default: return 'text-grid-danger';
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, height: 0 }}
      animate={{ opacity: 1, height: 'auto' }}
      exit={{ opacity: 0, height: 0 }}
      className="p-3 bg-grid-surface/50 border border-grid-border rounded-xl space-y-2"
    >
      <div className="flex items-center gap-2">
        <div className="flex-1 h-1.5 bg-grid-bg rounded-full overflow-hidden">
          <motion.div
            initial={{ width: 0 }}
            animate={{ width: '100%' }}
            className={`h-full transition-all duration-300 ${getStrengthWidth()} ${getStrengthColor()}`}
          />
        </div>
        <span className={`text-xs font-mono font-medium ${getStrengthTextColor()}`}>
          {strengthLabels[strength.label]}
        </span>
      </div>
      <div className="grid grid-cols-2 gap-1">
        <PasswordRequirement met={strength.minLength} text="至少8个字符" />
        <PasswordRequirement met={strength.hasUppercase} text="包含大写字母" />
        <PasswordRequirement met={strength.hasLowercase} text="包含小写字母" />
        <PasswordRequirement met={strength.hasNumber} text="包含数字" />
        <PasswordRequirement met={strength.hasSpecialChar} text="包含特殊字符" />
      </div>
    </motion.div>
  );
}

// ============================================
// Register Page Component
// ============================================

export function RegisterPage() {
  const navigate = useNavigate();
  const { isMobile } = useMobile();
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
  const [showSuccess, setShowSuccess] = useState(false);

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

      setShowSuccess(true);

      // Delay navigation for animation
      setTimeout(() => {
        navigate('/', { replace: true });
      }, 800);
    } catch (error) {
      // Error is handled by authStore
      console.error('Registration failed:', error);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center relative overflow-hidden bg-grid-bg">
      {/* Background Effects - simplified on mobile for performance */}
      {!isMobile && (
        <>
          <AnimatedGrid opacity={0.03} animate />
          <NeuralNetwork nodeCount={15} className="opacity-30" />
          <EnergyParticles count={25} />
          <ScanLine speed={10} />
        </>
      )}
      {isMobile && <AnimatedGrid opacity={0.02} animate={false} />}

      {/* Corner Power Pulses - hidden on mobile */}
      {!isMobile && (
        <>
          <div className="absolute top-20 left-20 opacity-20">
            <PowerPulse size={150} />
          </div>
          <div className="absolute bottom-20 right-20 opacity-20">
            <PowerPulse size={120} color="rgba(167, 139, 250, 0.3)" />
          </div>
        </>
      )}

      {/* Gradient Overlays */}
      <div className="absolute inset-0 bg-gradient-to-br from-grid-accent/5 via-transparent to-grid-isdp/5" />
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_80%_50%_at_50%_-20%,rgba(0,240,255,0.12),transparent)]" />

      {/* System Status - hidden on mobile */}
      {!isMobile && (
        <>
          <SystemStatus />
          <PlatformStats />
        </>
      )}

      {/* Main Content */}
      <motion.div
        variants={containerVariants}
        initial="hidden"
        animate="visible"
        className="w-full max-w-md px-4 relative z-10 py-8"
      >
        {/* Logo & Header */}
        <motion.div variants={itemVariants} className="text-center mb-6">
          <motion.div
            variants={logoVariants}
            className="relative inline-flex items-center justify-center w-20 h-20 mb-5"
          >
            {/* Outer Ring */}
            <div className="absolute inset-0 rounded-full border-2 border-grid-accent/30 animate-spin" style={{ animationDuration: '8s' }} />
            <div className="absolute inset-1 rounded-full border border-grid-accent/20" />

            {/* Inner Hexagon */}
            <div className="hexagon w-14 h-14 bg-gradient-to-br from-grid-accent/20 to-grid-accent/5 flex items-center justify-center">
              <UserPlus className="w-7 h-7 text-grid-accent glow-text-accent" />
            </div>

            {/* Pulse Effect */}
            <motion.div
              className="absolute inset-0 rounded-full border border-grid-accent/50"
              animate={{
                scale: [1, 1.3, 1],
                opacity: [0.5, 0, 0.5],
              }}
              transition={{
                duration: 2,
                repeat: Infinity,
                ease: 'easeInOut',
              }}
            />
          </motion.div>

          <motion.h1
            variants={itemVariants}
            className="text-3xl font-display font-bold text-grid-text tracking-tight mb-2"
          >
            <span className="text-gradient-animated">ACCESS</span>{' '}
            <span className="text-grid-text">REQUEST</span>
          </motion.h1>

          <motion.p variants={itemVariants} className="text-grid-muted text-sm">
            申请加入电网自主巡航系统 · 智能调度控制中心
          </motion.p>
        </motion.div>

        {/* Register Card */}
        <motion.div
          variants={itemVariants}
          className="panel-elevated p-6 relative overflow-hidden"
        >
          {/* Card Decoration */}
          <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-grid-accent/50 to-transparent" />
          <div className="absolute top-0 left-6 right-6 h-0.5 bg-gradient-to-r from-transparent via-grid-accent/30 to-transparent blur-sm" />

          {/* Success Overlay */}
          <AnimatePresence>
            {showSuccess && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="absolute inset-0 z-20 flex items-center justify-center bg-grid-bg/90 backdrop-blur-sm rounded-2xl"
              >
                <motion.div
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  className="flex flex-col items-center gap-4"
                >
                  <motion.div
                    animate={{ rotate: 360 }}
                    transition={{ duration: 1, ease: 'linear' }}
                  >
                    <Shield className="w-16 h-16 text-grid-success" />
                  </motion.div>
                  <p className="text-grid-success font-display font-bold text-lg">
                    注册成功
                  </p>
                  <p className="text-grid-muted text-sm">正在进入系统...</p>
                </motion.div>
              </motion.div>
            )}
          </AnimatePresence>

          <form onSubmit={handleSubmit} className="space-y-4 relative z-10">
            {/* Error Alert */}
            <AnimatePresence>
              {error && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                  className="overflow-hidden"
                >
                  <div className="flex items-start gap-3 p-4 bg-grid-danger/10 border border-grid-danger/30 rounded-xl">
                    <AlertCircle className="w-5 h-5 text-grid-danger flex-shrink-0 mt-0.5" />
                    <div className="flex-1">
                      <p className="text-sm text-grid-danger font-semibold">注册失败</p>
                      <p className="text-sm text-grid-danger/80 mt-1">{error}</p>
                    </div>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            {/* Username */}
            <motion.div variants={itemVariants}>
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
            </motion.div>

            {/* Email */}
            <motion.div variants={itemVariants}>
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
            </motion.div>

            {/* Full Name (Optional) */}
            <motion.div variants={itemVariants}>
              <TextInput
                label="姓名（可选）"
                name="fullName"
                value={formData.fullName}
                onChange={(e) => setFormData({ ...formData, fullName: e.target.value })}
                disabled={isLoading}
                placeholder="请输入姓名"
                autoComplete="name"
              />
            </motion.div>

            {/* Password */}
            <motion.div variants={itemVariants} className="space-y-2">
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

              {/* Password Strength Indicator */}
              <AnimatePresence>
                {formData.password && passwordStrength && (
                  <PasswordStrengthIndicator strength={passwordStrength} />
                )}
              </AnimatePresence>
            </motion.div>

            {/* Confirm Password */}
            <motion.div variants={itemVariants}>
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
            </motion.div>

            {/* Submit Button */}
            <motion.button
              variants={itemVariants}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              type="submit"
              disabled={isLoading || showSuccess}
              className="
                w-full py-3.5 px-6 rounded-xl font-display font-bold text-sm uppercase tracking-wider
                bg-gradient-to-r from-grid-accent to-grid-accent-dim
                text-grid-bg
                border border-grid-accent-bright/40
                shadow-[0_0_20px_rgba(0,240,255,0.3)]
                hover:shadow-[0_0_30px_rgba(0,240,255,0.5)]
                disabled:opacity-50 disabled:cursor-not-allowed
                transition-all duration-300
                flex items-center justify-center gap-3
                relative overflow-hidden
                group
                cursor-pointer
              "
            >
              {/* Shine Effect */}
              <div className="absolute inset-0 -translate-x-full group-hover:translate-x-full transition-transform duration-700 bg-gradient-to-r from-transparent via-white/20 to-transparent" />

              {isLoading ? (
                <>
                  <div className="ring-loader w-5 h-5" />
                  <span>注册中...</span>
                </>
              ) : (
                <>
                  <UserPlus className="w-5 h-5" />
                  <span>申请权限</span>
                  <ChevronRight className="w-4 h-4 opacity-50 group-hover:translate-x-1 transition-transform" />
                </>
              )}
            </motion.button>
          </form>

          {/* Footer Links */}
          <motion.div variants={itemVariants} className="mt-6 pt-6 border-t border-grid-border text-center">
            <p className="text-sm text-grid-muted">
              已有账户？{' '}
              <Link
                to="/login"
                className="text-grid-accent hover:text-grid-accent-bright transition-colors font-semibold"
              >
                立即登录
              </Link>
            </p>
          </motion.div>
        </motion.div>

        {/* Copyright */}
        <motion.p
          variants={itemVariants}
          className="text-center text-xs text-grid-dim mt-6 font-mono"
        >
          © {new Date().getFullYear()} GRID AUTOPILOT · v3.0
        </motion.p>
      </motion.div>
    </div>
  );
}

// Default export for lazy loading
export default RegisterPage;
