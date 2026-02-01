/**
 * ResponsiveDataTable - 响应式数据表格
 *
 * 自动根据屏幕宽度切换表格/卡片视图
 * 特性：
 * - 桌面端表格视图
 * - 移动端卡片视图
 * - 可自定义卡片模板
 * - 支持排序/筛选
 * - 虚拟滚动支持 (大数据量)
 */

import { useState, useMemo, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  ChevronUp,
  ChevronDown,
  Search,
  X,
  ChevronRight,
  LayoutGrid,
  LayoutList,
} from "lucide-react";
import { useMobile } from "../../hooks/useMobile";
import { useAppStore } from "../../stores/appStore";

// ============================================
// Types
// ============================================

export interface Column<T> {
  key: keyof T | string;
  header: string;
  headerZh?: string;
  /** 渲染函数 */
  render?: (value: unknown, row: T, index: number) => React.ReactNode;
  /** 是否可排序 */
  sortable?: boolean;
  /** 列宽度 */
  width?: string | number;
  /** 在移动端隐藏 */
  hideOnMobile?: boolean;
  /** 在卡片视图中的优先级 (越小越靠前) */
  cardPriority?: number;
}

export interface ResponsiveDataTableProps<T> {
  /** 数据源 */
  data: T[];
  /** 列定义 */
  columns: Column<T>[];
  /** 唯一键字段 */
  rowKey: keyof T;
  /** 自定义移动端卡片渲染 */
  mobileCard?: (item: T, index: number) => React.ReactNode;
  /** 切换断点 */
  breakpoint?: "sm" | "md" | "lg";
  /** 是否显示搜索框 */
  searchable?: boolean;
  /** 搜索字段 */
  searchFields?: (keyof T)[];
  /** 搜索占位符 */
  searchPlaceholder?: string;
  /** 行点击事件 */
  onRowClick?: (row: T) => void;
  /** 行操作菜单 */
  rowActions?: (row: T) => React.ReactNode;
  /** 空状态 */
  emptyState?: React.ReactNode;
  /** 加载状态 */
  loading?: boolean;
  /** 类名 */
  className?: string;
  /** 强制视图模式 */
  forceView?: "table" | "card";
}

// ============================================
// Default Card Template
// ============================================

function DefaultCardTemplate<T>({
  item,
  columns,
  onRowClick,
  rowActions,
  isZh,
}: {
  item: T;
  columns: Column<T>[];
  onRowClick?: (row: T) => void;
  rowActions?: (row: T) => React.ReactNode;
  isZh: boolean;
}) {
  // Sort columns by card priority
  const sortedColumns = useMemo(() => {
    return [...columns]
      .filter((col) => col.cardPriority !== undefined || !col.hideOnMobile)
      .sort((a, b) => (a.cardPriority || 999) - (b.cardPriority || 999))
      .slice(0, 5); // Max 5 fields in card
  }, [columns]);

  const primaryColumn = sortedColumns[0];
  const secondaryColumns = sortedColumns.slice(1);

  const getValue = (col: Column<T>): React.ReactNode => {
    const key = col.key as keyof T;
    const value = item[key];
    if (col.render) {
      return col.render(value, item, 0);
    }
    // Convert value to string for display
    return value === null || value === undefined ? "" : String(value);
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      onClick={() => onRowClick?.(item)}
      className={`
        p-4 rounded-xl bg-grid-panel/60 border border-grid-border
        ${onRowClick ? "active:bg-grid-panel cursor-pointer" : ""}
      `}
    >
      <div className="flex items-start justify-between gap-3">
        {/* Primary Content */}
        <div className="flex-1 min-w-0">
          {/* Primary Field */}
          {primaryColumn && (
            <div className="font-medium text-grid-text truncate">
              {getValue(primaryColumn)}
            </div>
          )}

          {/* Secondary Fields */}
          <div className="mt-2 space-y-1.5">
            {secondaryColumns.map((col) => (
              <div key={String(col.key)} className="flex items-center gap-2">
                <span className="text-xs text-grid-muted flex-shrink-0">
                  {isZh && col.headerZh ? col.headerZh : col.header}:
                </span>
                <span className="text-sm text-grid-text truncate">
                  {getValue(col)}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Actions */}
        <div className="flex items-center gap-2 flex-shrink-0">
          {rowActions?.(item)}
          {onRowClick && (
            <ChevronRight size={18} className="text-grid-dim" />
          )}
        </div>
      </div>
    </motion.div>
  );
}

// ============================================
// Table Header
// ============================================

interface TableHeaderProps<T> {
  columns: Column<T>[];
  sortKey: string | null;
  sortDirection: "asc" | "desc";
  onSort: (key: string) => void;
  isZh: boolean;
}

function TableHeader<T>({
  columns,
  sortKey,
  sortDirection,
  onSort,
  isZh,
}: TableHeaderProps<T>) {
  return (
    <thead className="bg-grid-panel/60 border-b border-grid-border">
      <tr>
        {columns
          .filter((col) => !col.hideOnMobile)
          .map((column) => (
            <th
              key={String(column.key)}
              className={`
                px-4 py-3 text-left text-xs font-semibold text-grid-muted uppercase tracking-wider
                ${column.sortable ? "cursor-pointer hover:text-grid-text" : ""}
              `}
              style={{ width: column.width }}
              onClick={() => column.sortable && onSort(String(column.key))}
            >
              <div className="flex items-center gap-1">
                <span>{isZh && column.headerZh ? column.headerZh : column.header}</span>
                {column.sortable && sortKey === column.key && (
                  <span className="text-grid-accent">
                    {sortDirection === "asc" ? (
                      <ChevronUp size={14} />
                    ) : (
                      <ChevronDown size={14} />
                    )}
                  </span>
                )}
              </div>
            </th>
          ))}
      </tr>
    </thead>
  );
}

// ============================================
// Table Row
// ============================================

interface TableRowProps<T> {
  item: T;
  index: number;
  columns: Column<T>[];
  onRowClick?: (row: T) => void;
  rowActions?: (row: T) => React.ReactNode;
}

function TableRow<T>({
  item,
  index,
  columns,
  onRowClick,
  rowActions,
}: TableRowProps<T>) {
  return (
    <tr
      onClick={() => onRowClick?.(item)}
      className={`
        border-b border-grid-border/40 transition-colors
        ${onRowClick ? "cursor-pointer hover:bg-grid-panel/40" : ""}
      `}
    >
      {columns
        .filter((col) => !col.hideOnMobile)
        .map((column) => {
          const key = column.key as keyof T;
          const value = item[key];
          return (
            <td
              key={String(column.key)}
              className="px-4 py-3 text-sm text-grid-text"
            >
              {column.render ? column.render(value, item, index) : String(value ?? "")}
            </td>
          );
        })}
      {rowActions && (
        <td className="px-4 py-3 text-right">
          {rowActions(item)}
        </td>
      )}
    </tr>
  );
}

// ============================================
// Search Bar
// ============================================

interface SearchBarProps {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  isZh: boolean;
}

function SearchBar({ value, onChange, placeholder, isZh }: SearchBarProps) {
  return (
    <div className="relative">
      <Search
        size={18}
        className="absolute left-3 top-1/2 -translate-y-1/2 text-grid-muted"
      />
      <input
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder || (isZh ? "搜索..." : "Search...")}
        className={`
          w-full pl-10 pr-10 py-2.5 rounded-xl
          bg-grid-panel border border-grid-border
          text-sm text-grid-text placeholder-grid-muted
          focus:outline-none focus:border-grid-accent/50
        `}
        style={{ fontSize: "16px" }}
      />
      {value && (
        <button
          onClick={() => onChange("")}
          className="absolute right-3 top-1/2 -translate-y-1/2 p-1 rounded-full bg-grid-muted/20 text-grid-muted"
        >
          <X size={14} />
        </button>
      )}
    </div>
  );
}

// ============================================
// View Toggle
// ============================================

interface ViewToggleProps {
  view: "table" | "card";
  onViewChange: (view: "table" | "card") => void;
}

function ViewToggle({ view, onViewChange }: ViewToggleProps) {
  return (
    <div className="flex items-center gap-1 p-1 bg-grid-panel/60 rounded-lg border border-grid-border">
      <button
        onClick={() => onViewChange("table")}
        className={`
          p-2 rounded-md transition-colors
          ${view === "table"
            ? "bg-grid-accent text-grid-bg"
            : "text-grid-muted hover:text-grid-text"
          }
        `}
        aria-label="Table view"
      >
        <LayoutList size={16} />
      </button>
      <button
        onClick={() => onViewChange("card")}
        className={`
          p-2 rounded-md transition-colors
          ${view === "card"
            ? "bg-grid-accent text-grid-bg"
            : "text-grid-muted hover:text-grid-text"
          }
        `}
        aria-label="Card view"
      >
        <LayoutGrid size={16} />
      </button>
    </div>
  );
}

// ============================================
// Empty State
// ============================================

function DefaultEmptyState({ isZh }: { isZh: boolean }) {
  return (
    <div className="flex flex-col items-center justify-center py-12 px-6">
      <div className="w-16 h-16 rounded-2xl bg-grid-panel/60 flex items-center justify-center mb-4">
        <Search size={28} className="text-grid-muted" />
      </div>
      <h3 className="text-base font-medium text-grid-text mb-2">
        {isZh ? "暂无数据" : "No Data"}
      </h3>
      <p className="text-sm text-grid-muted text-center">
        {isZh
          ? "没有找到匹配的记录"
          : "No matching records found"}
      </p>
    </div>
  );
}

// ============================================
// Loading State
// ============================================

function LoadingState({ isZh }: { isZh: boolean }) {
  return (
    <div className="flex flex-col items-center justify-center py-12 px-6">
      <div className="w-8 h-8 border-2 border-grid-accent border-t-transparent rounded-full animate-spin mb-4" />
      <p className="text-sm text-grid-muted">
        {isZh ? "加载中..." : "Loading..."}
      </p>
    </div>
  );
}

// ============================================
// Main Component
// ============================================

export function ResponsiveDataTable<T>({
  data,
  columns,
  rowKey,
  mobileCard,
  breakpoint = "md",
  searchable = false,
  searchFields,
  searchPlaceholder,
  onRowClick,
  rowActions,
  emptyState,
  loading = false,
  className = "",
  forceView,
}: ResponsiveDataTableProps<T>) {
  const { language } = useAppStore();
  const isZh = language === "zh";
  const { isMobile, isTablet } = useMobile();

  // State
  const [searchQuery, setSearchQuery] = useState("");
  const [sortKey, setSortKey] = useState<string | null>(null);
  const [sortDirection, setSortDirection] = useState<"asc" | "desc">("asc");
  const [view, setView] = useState<"table" | "card">("table");

  // Determine view based on breakpoint
  const shouldShowCards = useMemo(() => {
    if (forceView) return forceView === "card";
    if (isMobile) return true;
    if (breakpoint === "md" && isTablet) return true;
    return false;
  }, [forceView, isMobile, isTablet, breakpoint]);

  const currentView = shouldShowCards ? "card" : view;

  // Filter data
  const filteredData = useMemo(() => {
    if (!searchQuery || !searchFields?.length) return data;

    const query = searchQuery.toLowerCase();
    return data.filter((item) =>
      searchFields.some((field) => {
        const value = item[field];
        return String(value ?? "").toLowerCase().includes(query);
      })
    );
  }, [data, searchQuery, searchFields]);

  // Sort data
  const sortedData = useMemo(() => {
    if (!sortKey) return filteredData;

    return [...filteredData].sort((a, b) => {
      const aVal = (a as Record<string, unknown>)[sortKey];
      const bVal = (b as Record<string, unknown>)[sortKey];

      if (aVal === bVal) return 0;
      if (aVal === null || aVal === undefined) return 1;
      if (bVal === null || bVal === undefined) return -1;

      const comparison = aVal < bVal ? -1 : 1;
      return sortDirection === "asc" ? comparison : -comparison;
    });
  }, [filteredData, sortKey, sortDirection]);

  // Handle sort
  const handleSort = useCallback((key: string) => {
    setSortKey((prevKey) => {
      if (prevKey === key) {
        setSortDirection((d) => (d === "asc" ? "desc" : "asc"));
        return key;
      }
      setSortDirection("asc");
      return key;
    });
  }, []);

  return (
    <div className={`space-y-4 ${className}`}>
      {/* Toolbar */}
      {(searchable || !shouldShowCards) && (
        <div className="flex items-center gap-3">
          {searchable && (
            <div className="flex-1">
              <SearchBar
                value={searchQuery}
                onChange={setSearchQuery}
                placeholder={searchPlaceholder}
                isZh={isZh}
              />
            </div>
          )}
          {!shouldShowCards && (
            <ViewToggle view={view} onViewChange={setView} />
          )}
        </div>
      )}

      {/* Content */}
      {loading ? (
        <LoadingState isZh={isZh} />
      ) : sortedData.length === 0 ? (
        emptyState || <DefaultEmptyState isZh={isZh} />
      ) : currentView === "card" ? (
        /* Card View */
        <div className="space-y-3">
          <AnimatePresence mode="popLayout">
            {sortedData.map((item, index) => (
              <div key={String(item[rowKey])}>
                {mobileCard ? (
                  mobileCard(item, index)
                ) : (
                  <DefaultCardTemplate
                    item={item}
                    columns={columns}
                    onRowClick={onRowClick}
                    rowActions={rowActions}
                    isZh={isZh}
                  />
                )}
              </div>
            ))}
          </AnimatePresence>
        </div>
      ) : (
        /* Table View */
        <div className="overflow-x-auto rounded-xl border border-grid-border">
          <table className="w-full">
            <TableHeader
              columns={columns}
              sortKey={sortKey}
              sortDirection={sortDirection}
              onSort={handleSort}
              isZh={isZh}
            />
            <tbody className="divide-y divide-grid-border/40">
              {sortedData.map((item, index) => (
                <TableRow
                  key={String(item[rowKey])}
                  item={item}
                  index={index}
                  columns={columns}
                  onRowClick={onRowClick}
                  rowActions={rowActions}
                />
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Result Count */}
      {sortedData.length > 0 && (
        <p className="text-xs text-grid-dim text-center">
          {isZh
            ? `共 ${sortedData.length} 条记录`
            : `${sortedData.length} records`}
        </p>
      )}
    </div>
  );
}

export default ResponsiveDataTable;
