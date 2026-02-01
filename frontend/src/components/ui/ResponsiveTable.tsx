// ============================================
// Grid AutoPilot - Responsive Table Components
// ============================================

import React from "react";
import { ChevronRight, ChevronDown } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { useMobile } from "../../hooks/useMobile";

// ============================================
// Types
// ============================================

export interface TableColumn<T> {
  key: keyof T | string;
  header: string;
  headerZh?: string;
  /** Render custom cell content */
  render?: (value: T[keyof T], row: T, index: number) => React.ReactNode;
  /** Width on desktop (e.g., "150px", "20%") */
  width?: string;
  /** Show on mobile */
  showOnMobile?: boolean;
  /** Priority for mobile card display (lower = more important) */
  mobilePriority?: number;
  /** Alignment */
  align?: "left" | "center" | "right";
}

interface ResponsiveTableProps<T> {
  data: T[];
  columns: TableColumn<T>[];
  /** Unique key field */
  keyField: keyof T;
  /** Loading state */
  loading?: boolean;
  /** Empty state message */
  emptyMessage?: string;
  /** Row click handler */
  onRowClick?: (row: T) => void;
  /** Use card layout on mobile instead of table */
  mobileCardLayout?: boolean;
  /** Show expand/collapse for details on mobile */
  expandable?: boolean;
  /** Custom mobile card renderer */
  renderMobileCard?: (row: T, index: number) => React.ReactNode;
  className?: string;
}

// ============================================
// Desktop Table Row
// ============================================

interface TableRowProps<T> {
  row: T;
  columns: TableColumn<T>[];
  index: number;
  onClick?: (row: T) => void;
}

function TableRow<T>({ row, columns, index, onClick }: TableRowProps<T>) {
  return (
    <tr
      className={`
        border-b border-grid-border/50 last:border-b-0
        ${onClick ? "cursor-pointer hover:bg-grid-panel/60" : ""}
        transition-colors
      `}
      onClick={() => onClick?.(row)}
    >
      {columns.map((col) => {
        const value = row[col.key as keyof T];
        const content = col.render ? col.render(value, row, index) : String(value ?? "");

        return (
          <td
            key={String(col.key)}
            className={`
              px-4 py-3 text-sm
              ${col.align === "center" ? "text-center" : col.align === "right" ? "text-right" : "text-left"}
            `}
            style={{ width: col.width }}
          >
            {content}
          </td>
        );
      })}
    </tr>
  );
}

// ============================================
// Mobile Card Row
// ============================================

interface MobileCardRowProps<T> {
  row: T;
  columns: TableColumn<T>[];
  index: number;
  onClick?: (row: T) => void;
  expandable?: boolean;
}

function MobileCardRow<T>({
  row,
  columns,
  index,
  onClick,
  expandable,
}: MobileCardRowProps<T>) {
  const [expanded, setExpanded] = React.useState(false);

  // Sort columns by mobile priority
  const sortedColumns = [...columns]
    .filter((col) => col.showOnMobile !== false)
    .sort((a, b) => (a.mobilePriority ?? 99) - (b.mobilePriority ?? 99));

  const primaryColumns = sortedColumns.slice(0, 3);
  const secondaryColumns = sortedColumns.slice(3);

  const handleClick = () => {
    if (expandable && secondaryColumns.length > 0) {
      setExpanded(!expanded);
    } else if (onClick) {
      onClick(row);
    }
  };

  return (
    <motion.div
      className={`
        bg-grid-panel/40 border border-grid-border/50 rounded-xl p-4 mb-3
        ${onClick || expandable ? "cursor-pointer active:bg-grid-panel/60" : ""}
        transition-colors
      `}
      onClick={handleClick}
      whileTap={{ scale: 0.99 }}
    >
      {/* Primary info */}
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          {primaryColumns.map((col, i) => {
            const value = row[col.key as keyof T];
            const content = col.render ? col.render(value, row, index) : String(value ?? "");

            return (
              <div key={String(col.key)} className={i === 0 ? "" : "mt-1.5"}>
                {i > 0 && (
                  <span className="text-2xs text-grid-dim uppercase tracking-wide">
                    {col.headerZh || col.header}
                  </span>
                )}
                <div className={i === 0 ? "font-medium text-grid-text" : "text-sm text-grid-muted"}>
                  {content}
                </div>
              </div>
            );
          })}
        </div>

        {(expandable && secondaryColumns.length > 0) || onClick ? (
          <div className="flex-shrink-0 text-grid-muted">
            {expandable && secondaryColumns.length > 0 ? (
              <motion.div
                animate={{ rotate: expanded ? 90 : 0 }}
                transition={{ duration: 0.2 }}
              >
                <ChevronRight size={20} />
              </motion.div>
            ) : (
              <ChevronRight size={20} />
            )}
          </div>
        ) : null}
      </div>

      {/* Expandable secondary info */}
      <AnimatePresence>
        {expandable && expanded && secondaryColumns.length > 0 && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="pt-3 mt-3 border-t border-grid-border/50 grid grid-cols-2 gap-3">
              {secondaryColumns.map((col) => {
                const value = row[col.key as keyof T];
                const content = col.render ? col.render(value, row, index) : String(value ?? "");

                return (
                  <div key={String(col.key)}>
                    <span className="text-2xs text-grid-dim uppercase tracking-wide block">
                      {col.headerZh || col.header}
                    </span>
                    <div className="text-sm text-grid-text mt-0.5">{content}</div>
                  </div>
                );
              })}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

// ============================================
// Responsive Table Component
// ============================================

export function ResponsiveTable<T>({
  data,
  columns,
  keyField,
  loading,
  emptyMessage = "No data available",
  onRowClick,
  mobileCardLayout = true,
  expandable = true,
  renderMobileCard,
  className = "",
}: ResponsiveTableProps<T>) {
  const { isMobile, isTablet } = useMobile();
  const useMobileLayout = (isMobile || isTablet) && mobileCardLayout;

  // Loading state
  if (loading) {
    return (
      <div className="space-y-3">
        {[1, 2, 3].map((i) => (
          <div
            key={i}
            className="h-16 bg-grid-panel/40 border border-grid-border/30 rounded-xl animate-pulse"
          />
        ))}
      </div>
    );
  }

  // Empty state
  if (data.length === 0) {
    return (
      <div className="text-center py-12 text-grid-muted">
        <p>{emptyMessage}</p>
      </div>
    );
  }

  // Mobile card layout
  if (useMobileLayout) {
    return (
      <div className={className}>
        {data.map((row, index) =>
          renderMobileCard ? (
            <div key={String(row[keyField])}>{renderMobileCard(row, index)}</div>
          ) : (
            <MobileCardRow
              key={String(row[keyField])}
              row={row}
              columns={columns}
              index={index}
              onClick={onRowClick}
              expandable={expandable}
            />
          )
        )}
      </div>
    );
  }

  // Desktop table layout
  return (
    <div className={`overflow-x-auto ${className}`}>
      <table className="w-full">
        <thead>
          <tr className="border-b border-grid-border">
            {columns.map((col) => (
              <th
                key={String(col.key)}
                className={`
                  px-4 py-3 text-xs font-semibold text-grid-muted uppercase tracking-wider
                  ${col.align === "center" ? "text-center" : col.align === "right" ? "text-right" : "text-left"}
                `}
                style={{ width: col.width }}
              >
                {col.headerZh || col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.map((row, index) => (
            <TableRow
              key={String(row[keyField])}
              row={row}
              columns={columns}
              index={index}
              onClick={onRowClick}
            />
          ))}
        </tbody>
      </table>
    </div>
  );
}

// ============================================
// Simple Mobile List
// ============================================

interface MobileListProps<T> {
  items: T[];
  keyField: keyof T;
  renderItem: (item: T, index: number) => React.ReactNode;
  emptyMessage?: string;
  loading?: boolean;
  className?: string;
}

export function MobileList<T>({
  items,
  keyField,
  renderItem,
  emptyMessage = "No items",
  loading,
  className = "",
}: MobileListProps<T>) {
  if (loading) {
    return (
      <div className="space-y-2">
        {[1, 2, 3].map((i) => (
          <div
            key={i}
            className="h-14 bg-grid-panel/40 rounded-xl animate-pulse"
          />
        ))}
      </div>
    );
  }

  if (items.length === 0) {
    return (
      <div className="text-center py-8 text-grid-muted text-sm">
        {emptyMessage}
      </div>
    );
  }

  return (
    <div className={`space-y-2 ${className}`}>
      {items.map((item, index) => (
        <div key={String(item[keyField])}>{renderItem(item, index)}</div>
      ))}
    </div>
  );
}

// ============================================
// Exports
// ============================================

export default ResponsiveTable;
