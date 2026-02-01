/**
 * Login Page - Grid AutoPilot Command Center
 *
 * User authentication page with futuristic sci-fi design
 * Features: Neural network background, energy particles, electric glow effects
 */

import { useState, FormEvent, useEffect } from 'react';
import { useNavigate, useLocation, Link } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { LogIn, AlertCircle, Zap, Shield, Activity, ChevronRight } from 'lucide-react';
import { useMobile } from '../../hooks/useMobile';
import { useAuthStore } from '../../stores/authStore';
import { TextInput, PasswordInput, Checkbox } from '../../components/ui/FormInput';
import {
  AnimatedGrid,
  EnergyParticles,
  ScanLine,
  NeuralNetwork,
  PowerPulse,
} from '../../components/effects';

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
// Login Page Component
// ============================================

export function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { isMobile } = useMobile();
  const login = useAuthStore((state) => state.login);
  const error = useAuthStore((state) => state.error);
  const isLoading = useAuthStore((state) => state.isLoading);

  const [formData, setFormData] = useState({
    username: '',
    password: '',
    organization_slug: '',
    rememberMe: false,
  });

  const [formErrors, setFormErrors] = useState<Record<string, string>>({});
  const [showSuccess, setShowSuccess] = useState(false);

  // Get redirect path from location state or default to home
  const from = (location.state as any)?.from?.pathname || '/';

  const validate = () => {
    const errors: Record<string, string> = {};

    if (!formData.username.trim()) {
      errors.username = '请输入用户名';
    }

    if (!formData.password) {
      errors.password = '请输入密码';
    }

    setFormErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();

    if (!validate()) return;

    try {
      await login({
        username: formData.username,
        password: formData.password,
        organization_slug: formData.organization_slug || undefined,
      });

      setShowSuccess(true);

      // Delay navigation for animation
      setTimeout(() => {
        navigate(from, { replace: true });
      }, 800);
    } catch (error) {
      console.error('Login failed:', error);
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
        className="w-full max-w-md px-4 relative z-10"
      >
        {/* Logo & Header */}
        <motion.div variants={itemVariants} className="text-center mb-8">
          <motion.div
            variants={logoVariants}
            className="relative inline-flex items-center justify-center w-20 h-20 mb-5"
          >
            {/* Outer Ring */}
            <div className="absolute inset-0 rounded-full border-2 border-grid-accent/30 animate-spin" style={{ animationDuration: '8s' }} />
            <div className="absolute inset-1 rounded-full border border-grid-accent/20" />

            {/* Inner Hexagon */}
            <div className="hexagon w-14 h-14 bg-gradient-to-br from-grid-accent/20 to-grid-accent/5 flex items-center justify-center">
              <Zap className="w-7 h-7 text-grid-accent glow-text-accent" />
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
            <span className="text-gradient-animated">GRID</span>{' '}
            <span className="text-grid-text">AUTOPILOT</span>
          </motion.h1>

          <motion.p variants={itemVariants} className="text-grid-muted text-sm">
            电网自主巡航系统 · 智能调度控制中心
          </motion.p>
        </motion.div>

        {/* Login Card */}
        <motion.div
          variants={itemVariants}
          className="panel-elevated p-8 relative overflow-hidden"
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
                    身份验证成功
                  </p>
                  <p className="text-grid-muted text-sm">正在进入系统...</p>
                </motion.div>
              </motion.div>
            )}
          </AnimatePresence>

          <form onSubmit={handleSubmit} className="space-y-6 relative z-10">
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
                      <p className="text-sm text-grid-danger font-semibold">身份验证失败</p>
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

            {/* Password */}
            <motion.div variants={itemVariants}>
              <PasswordInput
                label="密码"
                name="password"
                value={formData.password}
                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                error={formErrors.password}
                required
                disabled={isLoading}
                placeholder="请输入密码"
                autoComplete="current-password"
              />
            </motion.div>

            {/* Remember Me */}
            <motion.div variants={itemVariants}>
              <Checkbox
                label="记住登录状态"
                checked={formData.rememberMe}
                onChange={(e) => setFormData({ ...formData, rememberMe: e.target.checked })}
                disabled={isLoading}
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
                  <span>验证中...</span>
                </>
              ) : (
                <>
                  <LogIn className="w-5 h-5" />
                  <span>进入系统</span>
                  <ChevronRight className="w-4 h-4 opacity-50 group-hover:translate-x-1 transition-transform" />
                </>
              )}
            </motion.button>
          </form>

          {/* Footer Links */}
          <motion.div variants={itemVariants} className="mt-6 pt-6 border-t border-grid-border space-y-3 text-center">
            <a
              href="/forgot-password"
              className="block text-sm text-grid-accent hover:text-grid-accent-bright transition-colors cursor-pointer"
            >
              忘记密码？
            </a>
            <p className="text-sm text-grid-muted">
              还没有账户？{' '}
              <Link
                to="/register"
                className="text-grid-accent hover:text-grid-accent-bright transition-colors font-semibold"
              >
                申请访问权限
              </Link>
            </p>
          </motion.div>
        </motion.div>

        {/* Copyright */}
        <motion.p
          variants={itemVariants}
          className="text-center text-xs text-grid-dim mt-8 font-mono"
        >
          © {new Date().getFullYear()} GRID AUTOPILOT · v3.0
        </motion.p>
      </motion.div>
    </div>
  );
}

// Default export for lazy loading
export default LoginPage;
