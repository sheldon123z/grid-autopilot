/**
 * IconButton - Reusable icon action button component
 * Supports multiple variants with hover glow effects
 */

import { memo } from 'react';
import { motion } from 'framer-motion';
import type { LucideIcon } from 'lucide-react';

type IconButtonVariant = 'default' | 'danger' | 'success' | 'warning' | 'primary';

interface IconButtonProps {
  icon: LucideIcon;
  onClick: () => void;
  variant?: IconButtonVariant;
  title?: string;
  disabled?: boolean;
  size?: 'sm' | 'md' | 'lg';
  className?: string;
}

const variantStyles: Record<IconButtonVariant, {
  text: string;
  hover: string;
  shadow: string;
}> = {
  default: {
    text: 'text-cyan-400',
    hover: 'hover:bg-cyan-500/20',
    shadow: '0 0 15px rgba(0, 240, 255, 0.4)',
  },
  danger: {
    text: 'text-red-400',
    hover: 'hover:bg-red-500/20',
    shadow: '0 0 15px rgba(239, 68, 68, 0.4)',
  },
  success: {
    text: 'text-green-400',
    hover: 'hover:bg-green-500/20',
    shadow: '0 0 15px rgba(34, 197, 94, 0.4)',
  },
  warning: {
    text: 'text-yellow-400',
    hover: 'hover:bg-yellow-500/20',
    shadow: '0 0 15px rgba(234, 179, 8, 0.4)',
  },
  primary: {
    text: 'text-purple-400',
    hover: 'hover:bg-purple-500/20',
    shadow: '0 0 15px rgba(167, 139, 250, 0.4)',
  },
};

const sizeStyles = {
  sm: { padding: 'p-1.5', icon: 'w-3.5 h-3.5' },
  md: { padding: 'p-2', icon: 'w-4 h-4' },
  lg: { padding: 'p-2.5', icon: 'w-5 h-5' },
};

export const IconButton = memo(function IconButton({
  icon: Icon,
  onClick,
  variant = 'default',
  title,
  disabled = false,
  size = 'md',
  className = '',
}: IconButtonProps) {
  const variantStyle = variantStyles[variant];
  const sizeStyle = sizeStyles[size];

  return (
    <motion.button
      onClick={onClick}
      disabled={disabled}
      title={title}
      className={`
        ${sizeStyle.padding} rounded-lg border border-transparent
        transition-all duration-300
        ${variantStyle.text}
        ${variantStyle.hover}
        hover:border-current hover:shadow-lg
        disabled:opacity-50 disabled:cursor-not-allowed
        ${className}
      `}
      whileHover={!disabled ? { scale: 1.1, boxShadow: variantStyle.shadow } : undefined}
      whileTap={!disabled ? { scale: 0.9 } : undefined}
    >
      <Icon className={sizeStyle.icon} />
    </motion.button>
  );
});

export default IconButton;
