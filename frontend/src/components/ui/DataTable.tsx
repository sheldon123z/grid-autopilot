/**
 * DataTable - High-performance virtual scrolling table component
 *
 * Features:
 * - Virtual scrolling for large datasets (100k+ rows)
 * - Column sorting (single and multi-column)
 * - Column filtering
 * - Column resizing
 * - Row selection
 * - Sticky headers
 * - Empty/loading states
 */

import {
  useRef,
  useState,
  useMemo,
  useCallback,
  CSSProperties,
  ReactNode,
} from "react";
import { useVirtualizer } from "@tanstack/react-virtual";
import {
  ChevronUp,
  ChevronDown,
  ChevronsUpDown,
  Search,
  X,
  GripVertical,
} from "lucide-react";
import { SkeletonTable } from "./LoadingState";
import { InlineEmpty } from "./EmptyState";
import { useLocale } from "../../hooks/useLocale";

// ============ Types ============

export type SortDirection = "asc" | "desc" | null;

export interface ColumnDef<T> {
  /** Unique column identifier */
  id: string;
  /** Column header text or component */
  header: string | ReactNode;
  /** Accessor function or key path */
  accessor: keyof T | ((row: T) => unknown);
  /** Column width (default: auto) */
  width?: number | string;
  /** Minimum width for resizing */
  minWidth?: number;
  /** Maximum width for resizing */
  maxWidth?: number;
  /** Whether column is sortable */
  sortable?: boolean;
  /** Whether column is filterable */
  filterable?: boolean;
  /** Whether column is resizable */
  resizable?: boolean;
  /** Custom cell renderer */
  cell?: (value: unknown, row: T, index: number) => ReactNode;
  /** Custom header renderer */
  headerCell?: () => ReactNode;
  /** Text alignment */
  align?: "left" | "center" | "right";
  /** Custom sort function */
  sortFn?: (a: T, b: T, direction: SortDirection) => number;
  /** Custom filter function */
  filterFn?: (row: T, filterValue: string) => boolean;
}

export interface SortState {
  columnId: string;
  direction: SortDirection;
}

export interface DataTableProps<T> {
  /** Table data */
  data: T[];
  /** Column definitions */
  columns: ColumnDef<T>[];
  /** Loading state */
  loading?: boolean;
  /** Row height for virtualization */
  rowHeight?: number;
  /** Container height */
  height?: number | string;
  /** Additional className */
  className?: string;
  /** Row key extractor */
  getRowId?: (row: T, index: number) => string | number;
  /** Controlled sort state */
  sortState?: SortState | null;
  /** Sort change callback */
  onSortChange?: (sort: SortState | null) => void;
  /** Row click callback */
  onRowClick?: (row: T, index: number) => void;
  /** Row selection state */
  selectedRowIds?: Set<string | number>;
  /** Row selection callback */
  onRowSelect?: (ids: Set<string | number>) => void;
  /** Enable row selection */
  selectable?: boolean;
  /** Custom empty state message */
  emptyMessage?: string;
  /** Sticky header */
  stickyHeader?: boolean;
  /** Overscan count for virtualization */
  overscan?: number;
  /** Enable global search */
  searchable?: boolean;
  /** Search placeholder */
  searchPlaceholder?: string;
  /** External search value (controlled) */
  searchValue?: string;
  /** Search change callback */
  onSearchChange?: (value: string) => void;
}

// ============ Helper Functions ============

function getValue<T>(row: T, accessor: keyof T | ((row: T) => unknown)): unknown {
  if (typeof accessor === "function") {
    return accessor(row);
  }
  return row[accessor];
}

function defaultSortFn<T>(
  a: T,
  b: T,
  accessor: keyof T | ((row: T) => unknown),
  direction: SortDirection
): number {
  const valueA = getValue(a, accessor);
  const valueB = getValue(b, accessor);

  if (valueA === valueB) return 0;
  if (valueA == null) return 1;
  if (valueB == null) return -1;

  let comparison = 0;
  if (typeof valueA === "string" && typeof valueB === "string") {
    comparison = valueA.localeCompare(valueB);
  } else if (typeof valueA === "number" && typeof valueB === "number") {
    comparison = valueA - valueB;
  } else {
    comparison = String(valueA).localeCompare(String(valueB));
  }

  return direction === "desc" ? -comparison : comparison;
}

// ============ Sub-components ============

interface SortIconProps {
  direction: SortDirection;
}

function SortIcon({ direction }: SortIconProps) {
  if (direction === "asc") {
    return <ChevronUp className="w-4 h-4 text-cyan-400" />;
  }
  if (direction === "desc") {
    return <ChevronDown className="w-4 h-4 text-cyan-400" />;
  }
  return <ChevronsUpDown className="w-4 h-4 text-grid-muted opacity-50" />;
}

interface ColumnResizerProps {
  onResize: (delta: number) => void;
  onResizeEnd: () => void;
}

function ColumnResizer({ onResize, onResizeEnd }: ColumnResizerProps) {
  const handleMouseDown = useCallback(
    (e: React.MouseEvent) => {
      e.preventDefault();
      const startX = e.clientX;

      const handleMouseMove = (moveEvent: MouseEvent) => {
        const delta = moveEvent.clientX - startX;
        onResize(delta);
      };

      const handleMouseUp = () => {
        document.removeEventListener("mousemove", handleMouseMove);
        document.removeEventListener("mouseup", handleMouseUp);
        onResizeEnd();
      };

      document.addEventListener("mousemove", handleMouseMove);
      document.addEventListener("mouseup", handleMouseUp);
    },
    [onResize, onResizeEnd]
  );

  return (
    <div
      className="absolute right-0 top-0 bottom-0 w-1 cursor-col-resize
                 hover:bg-cyan-400/50 group-hover:bg-grid-border/50
                 transition-colors"
      onMouseDown={handleMouseDown}
    >
      <GripVertical className="absolute top-1/2 right-0 -translate-y-1/2 w-3 h-3 text-grid-muted opacity-0 group-hover:opacity-100" />
    </div>
  );
}

// ============ Main Component ============

export function DataTable<T>({
  data,
  columns,
  loading = false,
  rowHeight = 48,
  height = 400,
  className = "",
  getRowId = (_, index) => index,
  sortState,
  onSortChange,
  onRowClick,
  selectedRowIds,
  onRowSelect,
  selectable = false,
  emptyMessage,
  stickyHeader = true,
  overscan = 5,
  searchable = false,
  searchPlaceholder,
  searchValue: externalSearchValue,
  onSearchChange,
}: DataTableProps<T>) {
  const { t } = useLocale();
  const parentRef = useRef<HTMLDivElement>(null);
  const [internalSearchValue, setInternalSearchValue] = useState("");
  const [columnWidths, setColumnWidths] = useState<Record<string, number>>({});
  const [resizingColumn, setResizingColumn] = useState<string | null>(null);

  // Search value (controlled or uncontrolled)
  const searchValue = externalSearchValue ?? internalSearchValue;
  const setSearchValue = onSearchChange ?? setInternalSearchValue;

  // Filter data by search
  const filteredData = useMemo(() => {
    if (!searchValue.trim()) return data;

    const lowerSearch = searchValue.toLowerCase();
    return data.filter((row) => {
      return columns.some((col) => {
        if (col.filterable === false) return false;
        if (col.filterFn) return col.filterFn(row, searchValue);
        const value = getValue(row, col.accessor);
        return String(value ?? "").toLowerCase().includes(lowerSearch);
      });
    });
  }, [data, searchValue, columns]);

  // Sort data
  const sortedData = useMemo(() => {
    if (!sortState?.direction) return filteredData;

    const column = columns.find((c) => c.id === sortState.columnId);
    if (!column) return filteredData;

    return [...filteredData].sort((a, b) => {
      if (column.sortFn) {
        return column.sortFn(a, b, sortState.direction);
      }
      return defaultSortFn(a, b, column.accessor, sortState.direction);
    });
  }, [filteredData, sortState, columns]);

  // Virtualization
  const rowVirtualizer = useVirtualizer({
    count: sortedData.length,
    getScrollElement: () => parentRef.current,
    estimateSize: () => rowHeight,
    overscan,
  });

  // Handle sort click
  const handleSort = useCallback(
    (columnId: string) => {
      if (!onSortChange) return;

      if (sortState?.columnId !== columnId) {
        onSortChange({ columnId, direction: "asc" });
      } else if (sortState.direction === "asc") {
        onSortChange({ columnId, direction: "desc" });
      } else {
        onSortChange(null);
      }
    },
    [sortState, onSortChange]
  );

  // Handle row selection
  const handleRowClick = useCallback(
    (row: T, index: number) => {
      if (selectable && onRowSelect) {
        const id = getRowId(row, index);
        const newSelectedIds = new Set(selectedRowIds);
        if (newSelectedIds.has(id)) {
          newSelectedIds.delete(id);
        } else {
          newSelectedIds.add(id);
        }
        onRowSelect(newSelectedIds);
      }
      onRowClick?.(row, index);
    },
    [selectable, onRowSelect, onRowClick, selectedRowIds, getRowId]
  );

  // Handle column resize
  const handleColumnResize = useCallback(
    (columnId: string, delta: number) => {
      setColumnWidths((prev) => {
        const column = columns.find((c) => c.id === columnId);
        const currentWidth = prev[columnId] || (typeof column?.width === "number" ? column.width : 150);
        const newWidth = Math.max(
          column?.minWidth ?? 50,
          Math.min(column?.maxWidth ?? 500, currentWidth + delta)
        );
        return { ...prev, [columnId]: newWidth };
      });
    },
    [columns]
  );

  // Get column style
  const getColumnStyle = useCallback(
    (column: ColumnDef<T>): CSSProperties => {
      const width = columnWidths[column.id] || column.width;
      return {
        width: typeof width === "number" ? `${width}px` : width || "auto",
        minWidth: column.minWidth,
        maxWidth: column.maxWidth,
        textAlign: column.align || "left",
        flex: width ? "none" : 1,
      };
    },
    [columnWidths]
  );

  // Loading state
  if (loading) {
    return (
      <div className={className}>
        <SkeletonTable rows={8} columns={columns.length} />
      </div>
    );
  }

  return (
    <div className={`flex flex-col ${className}`}>
      {/* Search bar */}
      {searchable && (
        <div className="flex items-center gap-2 p-3 border-b border-grid-border bg-grid-panel/50">
          <Search className="w-4 h-4 text-grid-muted" />
          <input
            type="text"
            value={searchValue}
            onChange={(e) => setSearchValue(e.target.value)}
            placeholder={searchPlaceholder || t("common.search")}
            className="flex-1 bg-transparent text-sm text-grid-text placeholder:text-grid-muted
                       focus:outline-none"
          />
          {searchValue && (
            <button
              onClick={() => setSearchValue("")}
              className="p-1 rounded hover:bg-grid-surface transition-colors"
            >
              <X className="w-4 h-4 text-grid-muted" />
            </button>
          )}
        </div>
      )}

      {/* Table container */}
      <div
        ref={parentRef}
        className="overflow-auto"
        style={{ height }}
      >
        <div
          style={{
            height: `${rowVirtualizer.getTotalSize() + (stickyHeader ? rowHeight : 0)}px`,
            width: "100%",
            position: "relative",
          }}
        >
          {/* Header */}
          <div
            className={`flex border-b border-grid-border bg-grid-panel ${
              stickyHeader ? "sticky top-0 z-10" : ""
            }`}
            style={{ height: rowHeight }}
          >
            {columns.map((column) => (
              <div
                key={column.id}
                className={`relative flex items-center px-4 py-2 group
                           ${column.sortable !== false && onSortChange ? "cursor-pointer hover:bg-grid-surface/50" : ""}
                           ${resizingColumn === column.id ? "bg-grid-surface/30" : ""}`}
                style={getColumnStyle(column)}
                onClick={() => column.sortable !== false && handleSort(column.id)}
              >
                {column.headerCell ? (
                  column.headerCell()
                ) : (
                  <span className="text-xs font-semibold text-grid-muted uppercase tracking-wider truncate">
                    {column.header}
                  </span>
                )}
                {column.sortable !== false && onSortChange && (
                  <SortIcon
                    direction={
                      sortState?.columnId === column.id ? sortState.direction : null
                    }
                  />
                )}
                {column.resizable !== false && (
                  <ColumnResizer
                    onResize={(delta) => {
                      setResizingColumn(column.id);
                      handleColumnResize(column.id, delta);
                    }}
                    onResizeEnd={() => setResizingColumn(null)}
                  />
                )}
              </div>
            ))}
          </div>

          {/* Empty state */}
          {sortedData.length === 0 && (
            <InlineEmpty
              message={emptyMessage || t("common.noData")}
              className="absolute inset-0 top-12"
            />
          )}

          {/* Virtual rows */}
          {rowVirtualizer.getVirtualItems().map((virtualRow) => {
            const row = sortedData[virtualRow.index];
            const rowId = getRowId(row, virtualRow.index);
            const isSelected = selectedRowIds?.has(rowId);

            return (
              <div
                key={virtualRow.key}
                className={`absolute left-0 right-0 flex items-center border-b border-grid-border/30
                           ${onRowClick || selectable ? "cursor-pointer hover:bg-grid-surface/30" : ""}
                           ${isSelected ? "bg-cyan-500/10" : ""}
                           transition-colors`}
                style={{
                  height: `${virtualRow.size}px`,
                  transform: `translateY(${virtualRow.start + (stickyHeader ? rowHeight : 0)}px)`,
                }}
                onClick={() => handleRowClick(row, virtualRow.index)}
              >
                {columns.map((column) => {
                  const value = getValue(row, column.accessor);
                  return (
                    <div
                      key={column.id}
                      className="px-4 py-2 truncate text-sm text-grid-text"
                      style={getColumnStyle(column)}
                    >
                      {column.cell
                        ? column.cell(value, row, virtualRow.index)
                        : String(value ?? "")}
                    </div>
                  );
                })}
              </div>
            );
          })}
        </div>
      </div>

      {/* Footer with count */}
      <div className="flex items-center justify-between px-4 py-2 border-t border-grid-border bg-grid-panel/30 text-xs text-grid-muted">
        <span>
          {t("common.showing")} {sortedData.length} {t("common.of")} {data.length} {t("common.rows")}
        </span>
        {selectedRowIds && selectedRowIds.size > 0 && (
          <span className="text-cyan-400">
            {selectedRowIds.size} {t("common.selected")}
          </span>
        )}
      </div>
    </div>
  );
}

export default DataTable;
