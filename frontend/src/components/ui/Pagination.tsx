/**
 * Pagination - Reusable pagination component with sci-fi styling
 * Features animated page buttons and item count display
 */

import { memo } from 'react';
import { motion } from 'framer-motion';
import { ChevronLeft, ChevronRight, Activity } from 'lucide-react';

interface PaginationProps {
  page: number;
  pageSize: number;
  total: number;
  currentCount: number;
  onPageChange: (page: number) => void;
  className?: string;
  showItemCount?: boolean;
  itemLabel?: string;
  accentColor?: string;
}

export const Pagination = memo(function Pagination({
  page,
  pageSize,
  total,
  currentCount,
  onPageChange,
  className = '',
  showItemCount = true,
  itemLabel = 'items',
  accentColor = 'cyan',
}: PaginationProps) {
  const hasNextPage = currentCount >= pageSize;
  const hasPrevPage = page > 1;
  const totalPages = Math.ceil(total / pageSize);

  const accentClasses = {
    cyan: {
      button: 'hover:border-cyan-500/50 hover:text-cyan-400',
      current: 'bg-cyan-500/10 border-cyan-500/30 text-cyan-400',
      icon: 'text-cyan-400',
    },
    purple: {
      button: 'hover:border-purple-500/50 hover:text-purple-400',
      current: 'bg-purple-500/10 border-purple-500/30 text-purple-400',
      icon: 'text-purple-400',
    },
    pink: {
      button: 'hover:border-pink-500/50 hover:text-pink-400',
      current: 'bg-pink-500/10 border-pink-500/30 text-pink-400',
      icon: 'text-pink-400',
    },
  };

  const accent = accentClasses[accentColor as keyof typeof accentClasses] ?? accentClasses.cyan;

  return (
    <div className={`flex items-center justify-between text-sm text-grid-muted ${className}`}>
      {showItemCount && (
        <span className="flex items-center gap-2">
          <Activity className={`w-4 h-4 ${accent.icon}`} />
          Showing {currentCount} of {total} {itemLabel}
        </span>
      )}

      <div className="flex items-center gap-2">
        <motion.button
          onClick={() => onPageChange(Math.max(1, page - 1))}
          disabled={!hasPrevPage}
          className={`
            flex items-center gap-1 px-4 py-2 rounded-lg
            bg-grid-surface/50 border border-grid-border/50
            ${accent.button}
            disabled:opacity-50 disabled:cursor-not-allowed
            transition-all duration-300
          `}
          whileHover={hasPrevPage ? { scale: 1.02 } : undefined}
          whileTap={hasPrevPage ? { scale: 0.98 } : undefined}
        >
          <ChevronLeft className="w-4 h-4" />
          Previous
        </motion.button>

        <span className={`px-4 py-2 rounded-lg font-medium ${accent.current}`}>
          Page {page}
          {totalPages > 0 && ` / ${totalPages}`}
        </span>

        <motion.button
          onClick={() => onPageChange(page + 1)}
          disabled={!hasNextPage}
          className={`
            flex items-center gap-1 px-4 py-2 rounded-lg
            bg-grid-surface/50 border border-grid-border/50
            ${accent.button}
            disabled:opacity-50 disabled:cursor-not-allowed
            transition-all duration-300
          `}
          whileHover={hasNextPage ? { scale: 1.02 } : undefined}
          whileTap={hasNextPage ? { scale: 0.98 } : undefined}
        >
          Next
          <ChevronRight className="w-4 h-4" />
        </motion.button>
      </div>
    </div>
  );
});

export default Pagination;
