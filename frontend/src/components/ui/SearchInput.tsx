/**
 * SearchInput - Reusable search input component with glow effect
 * Features animated glow border on focus, clear button, and customizable styles
 */

import { memo, useState, forwardRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Search, X } from 'lucide-react';

interface SearchInputProps {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  className?: string;
  glowColor?: string;
  onFocus?: () => void;
  onBlur?: () => void;
  disabled?: boolean;
  size?: 'sm' | 'md' | 'lg';
}

const sizeStyles = {
  sm: {
    input: 'py-2 pl-9 pr-9 text-sm',
    icon: 'left-3 w-4 h-4',
    clearBtn: 'right-2.5',
    clearIcon: 'w-3.5 h-3.5',
  },
  md: {
    input: 'py-3 pl-12 pr-10 text-base',
    icon: 'left-4 w-5 h-5',
    clearBtn: 'right-4',
    clearIcon: 'w-4 h-4',
  },
  lg: {
    input: 'py-4 pl-14 pr-12 text-lg',
    icon: 'left-5 w-6 h-6',
    clearBtn: 'right-5',
    clearIcon: 'w-5 h-5',
  },
};

export const SearchInput = memo(forwardRef<HTMLInputElement, SearchInputProps>(
  function SearchInput(
    {
      value,
      onChange,
      placeholder = 'Search...',
      className = '',
      glowColor = 'rgba(0, 240, 255, 0.5)',
      onFocus,
      onBlur,
      disabled = false,
      size = 'md',
    },
    ref
  ) {
    const [isFocused, setIsFocused] = useState(false);
    const styles = sizeStyles[size];

    function handleFocus(): void {
      setIsFocused(true);
      onFocus?.();
    }

    function handleBlur(): void {
      setIsFocused(false);
      onBlur?.();
    }

    function handleClear(): void {
      onChange('');
    }

    return (
      <div className={`relative ${className}`}>
        {/* Glow effect */}
        <motion.div
          className="absolute -inset-0.5 rounded-xl"
          style={{
            background: `linear-gradient(90deg, ${glowColor}, ${glowColor})`,
            opacity: isFocused ? 0.6 : 0,
          }}
          animate={isFocused ? {
            opacity: [0.4, 0.7, 0.4],
          } : {
            opacity: 0,
          }}
          transition={{ duration: 2, repeat: Infinity }}
        />

        <div className="relative">
          <Search
            className={`absolute top-1/2 -translate-y-1/2 transition-colors duration-300 ${styles.icon} ${
              isFocused ? 'text-cyan-400' : 'text-grid-muted'
            }`}
          />
          <input
            ref={ref}
            type="text"
            value={value}
            onChange={(e) => onChange(e.target.value)}
            onFocus={handleFocus}
            onBlur={handleBlur}
            placeholder={placeholder}
            disabled={disabled}
            className={`
              w-full rounded-xl
              bg-grid-surface/80 backdrop-blur-sm
              border border-grid-border/50
              text-white placeholder:text-grid-muted
              focus:outline-none focus:border-cyan-500/50
              transition-all duration-300
              disabled:opacity-50 disabled:cursor-not-allowed
              ${styles.input}
            `}
          />
          <AnimatePresence>
            {value && (
              <motion.button
                type="button"
                initial={{ opacity: 0, scale: 0.8 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.8 }}
                onClick={handleClear}
                className={`absolute top-1/2 -translate-y-1/2 p-1 rounded-full hover:bg-grid-panel ${styles.clearBtn}`}
              >
                <X className={`text-grid-muted ${styles.clearIcon}`} />
              </motion.button>
            )}
          </AnimatePresence>
        </div>
      </div>
    );
  }
));

export default SearchInput;
