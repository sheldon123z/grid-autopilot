/**
 * ExportButton - Export data to multiple formats (JSON, CSV, Excel)
 *
 * Features:
 * - Dropdown menu with format options
 * - Loading state during export
 * - Customizable formats
 * - i18n support
 */

import React, { useState, useRef, useEffect, useCallback } from "react";
import {
  Download,
  ChevronDown,
  FileJson,
  FileSpreadsheet,
  FileText,
  Check,
  Loader2,
} from "lucide-react";
import { useLocale } from "../../hooks/useLocale";

// ============ Types ============

export type ExportFormat = "json" | "csv" | "excel";

export interface ExportOption {
  format: ExportFormat;
  label?: string;
  icon?: React.ReactNode;
  disabled?: boolean;
}

export interface ExportButtonProps<T = unknown> {
  /** Data to export */
  data: T[] | (() => T[] | Promise<T[]>);
  /** Filename without extension */
  filename?: string;
  /** Available formats */
  formats?: ExportFormat[];
  /** Custom export options */
  options?: ExportOption[];
  /** Column headers mapping (key -> display name) */
  headers?: Record<string, string>;
  /** Columns to include (default: all) */
  columns?: string[];
  /** Custom export handler */
  onExport?: (format: ExportFormat, data: T[]) => Promise<void> | void;
  /** Export success callback */
  onSuccess?: (format: ExportFormat) => void;
  /** Export error callback */
  onError?: (error: Error, format: ExportFormat) => void;
  /** Additional className */
  className?: string;
  /** Disabled state */
  disabled?: boolean;
  /** Size variant */
  size?: "sm" | "md";
  /** Button variant */
  variant?: "primary" | "secondary" | "ghost";
  /** Show label */
  showLabel?: boolean;
}

// ============ Export Utilities ============

function downloadFile(content: string | Blob, filename: string, mimeType: string) {
  const blob = content instanceof Blob ? content : new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

function exportToJSON<T>(data: T[], filename: string) {
  const content = JSON.stringify(data, null, 2);
  downloadFile(content, `${filename}.json`, "application/json");
}

function exportToCSV<T extends object>(
  data: T[],
  filename: string,
  headers?: Record<string, string>,
  columns?: string[]
) {
  if (data.length === 0) {
    downloadFile("", `${filename}.csv`, "text/csv");
    return;
  }

  // Get columns from first item if not specified
  const keys = columns || Object.keys(data[0]);

  // Build header row
  const headerRow = keys.map((key) => {
    const label = headers?.[key] || key;
    // Escape quotes and wrap in quotes if contains comma
    return label.includes(",") || label.includes('"')
      ? `"${label.replace(/"/g, '""')}"`
      : label;
  });

  // Build data rows
  const rows = data.map((item) =>
    keys.map((key) => {
      const value = (item as Record<string, unknown>)[key];
      const str = value == null ? "" : String(value);
      return str.includes(",") || str.includes('"') || str.includes("\n")
        ? `"${str.replace(/"/g, '""')}"`
        : str;
    })
  );

  const csv = [headerRow.join(","), ...rows.map((row) => row.join(","))].join("\n");
  downloadFile(csv, `${filename}.csv`, "text/csv;charset=utf-8");
}

function exportToExcel<T extends object>(
  data: T[],
  filename: string,
  headers?: Record<string, string>,
  columns?: string[]
) {
  // Simple XML-based Excel export (works without external libraries)
  if (data.length === 0) {
    downloadFile("", `${filename}.xlsx`, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet");
    return;
  }

  const keys = columns || Object.keys(data[0]);

  // Build XML
  const headerCells = keys
    .map((key) => `<Cell><Data ss:Type="String">${escapeXml(headers?.[key] || key)}</Data></Cell>`)
    .join("");

  const dataRows = data
    .map((item) => {
      const cells = keys
        .map((key) => {
          const value = (item as Record<string, unknown>)[key];
          const type = typeof value === "number" ? "Number" : "String";
          return `<Cell><Data ss:Type="${type}">${escapeXml(String(value ?? ""))}</Data></Cell>`;
        })
        .join("");
      return `<Row>${cells}</Row>`;
    })
    .join("");

  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<?mso-application progid="Excel.Sheet"?>
<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet"
  xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">
  <Worksheet ss:Name="Sheet1">
    <Table>
      <Row ss:StyleID="Header">${headerCells}</Row>
      ${dataRows}
    </Table>
  </Worksheet>
  <Styles>
    <Style ss:ID="Header">
      <Font ss:Bold="1"/>
      <Interior ss:Color="#1e293b" ss:Pattern="Solid"/>
    </Style>
  </Styles>
</Workbook>`;

  downloadFile(xml, `${filename}.xls`, "application/vnd.ms-excel");
}

function escapeXml(str: string): string {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&apos;");
}

// ============ Constants ============

const FORMAT_ICONS: Record<ExportFormat, React.ReactNode> = {
  json: <FileJson className="w-4 h-4" />,
  csv: <FileText className="w-4 h-4" />,
  excel: <FileSpreadsheet className="w-4 h-4" />,
};

const DEFAULT_FORMATS: ExportFormat[] = ["json", "csv", "excel"];

// ============ Component ============

export function ExportButton<T extends object>({
  data,
  filename = "export",
  formats = DEFAULT_FORMATS,
  options,
  headers,
  columns,
  onExport,
  onSuccess,
  onError,
  className = "",
  disabled = false,
  size = "md",
  variant = "secondary",
  showLabel = true,
}: ExportButtonProps<T>) {
  const { t } = useLocale();
  const [isOpen, setIsOpen] = useState(false);
  const [isExporting, setIsExporting] = useState(false);
  const [exportingFormat, setExportingFormat] = useState<ExportFormat | null>(null);
  const [lastExported, setLastExported] = useState<ExportFormat | null>(null);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);

  // Build export options
  const exportOptions: ExportOption[] = options || formats.map((format) => ({ format }));

  // Close dropdown on outside click
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(e.target as Node) &&
        triggerRef.current &&
        !triggerRef.current.contains(e.target as Node)
      ) {
        setIsOpen(false);
      }
    };

    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  // Reset last exported after 2 seconds
  useEffect(() => {
    if (lastExported) {
      const timer = setTimeout(() => setLastExported(null), 2000);
      return () => clearTimeout(timer);
    }
  }, [lastExported]);

  // Handle export
  const handleExport = useCallback(
    async (format: ExportFormat) => {
      setIsExporting(true);
      setExportingFormat(format);

      try {
        // Get data (support async data fetching)
        const exportData = typeof data === "function" ? await data() : data;

        if (onExport) {
          // Custom export handler
          await onExport(format, exportData);
        } else {
          // Default export logic
          switch (format) {
            case "json":
              exportToJSON(exportData, filename);
              break;
            case "csv":
              exportToCSV(exportData, filename, headers, columns);
              break;
            case "excel":
              exportToExcel(exportData, filename, headers, columns);
              break;
          }
        }

        setLastExported(format);
        onSuccess?.(format);
      } catch (error) {
        onError?.(error as Error, format);
      } finally {
        setIsExporting(false);
        setExportingFormat(null);
        setIsOpen(false);
      }
    },
    [data, filename, headers, columns, onExport, onSuccess, onError]
  );

  // Format labels
  const getFormatLabel = useCallback(
    (format: ExportFormat) => {
      switch (format) {
        case "json":
          return t("export.json");
        case "csv":
          return t("export.csv");
        case "excel":
          return t("export.excel");
      }
    },
    [t]
  );

  // Size styles
  const sizeStyles = {
    sm: "h-8 text-xs px-2.5 gap-1.5",
    md: "h-9 text-sm px-3 gap-2",
  };

  // Variant styles
  const variantStyles = {
    primary: "btn-primary",
    secondary: "btn-secondary",
    ghost: "btn-ghost",
  };

  return (
    <div className={`relative inline-block ${className}`}>
      {/* Trigger button */}
      <button
        ref={triggerRef}
        onClick={() => !disabled && !isExporting && setIsOpen(!isOpen)}
        disabled={disabled || isExporting}
        className={`
          flex items-center rounded-lg
          disabled:opacity-50 disabled:cursor-not-allowed
          ${variantStyles[variant]}
          ${sizeStyles[size]}
        `}
      >
        {isExporting ? (
          <Loader2 className="w-4 h-4 animate-spin" />
        ) : (
          <Download className="w-4 h-4" />
        )}
        {showLabel && (
          <span>{isExporting ? t("export.exporting") : t("export.export")}</span>
        )}
        <ChevronDown
          className={`w-3 h-3 ml-1 transition-transform ${isOpen ? "rotate-180" : ""}`}
        />
      </button>

      {/* Dropdown */}
      {isOpen && (
        <div
          ref={dropdownRef}
          className="absolute top-full right-0 mt-1 z-50 w-44
                     bg-grid-panel border border-grid-border rounded-xl
                     shadow-2xl shadow-black/30 overflow-hidden
                     animate-[fadeIn_0.15s_ease-out]"
        >
          <div className="p-1">
            {exportOptions.map((option) => {
              const { format, label, icon, disabled: optionDisabled } = option;
              const isCurrentlyExporting = exportingFormat === format;
              const wasLastExported = lastExported === format;

              return (
                <button
                  key={format}
                  onClick={() => !optionDisabled && handleExport(format)}
                  disabled={optionDisabled || isExporting}
                  className={`
                    w-full flex items-center justify-between px-3 py-2 rounded-lg
                    text-sm transition-all duration-150
                    disabled:opacity-50 disabled:cursor-not-allowed
                    ${wasLastExported
                      ? "bg-green-500/20 text-green-400"
                      : "text-grid-text hover:bg-grid-surface"}
                  `}
                >
                  <div className="flex items-center gap-2">
                    {isCurrentlyExporting ? (
                      <Loader2 className="w-4 h-4 animate-spin text-cyan-400" />
                    ) : wasLastExported ? (
                      <Check className="w-4 h-4 text-green-400" />
                    ) : (
                      icon || FORMAT_ICONS[format]
                    )}
                    <span>{label || getFormatLabel(format)}</span>
                  </div>
                  <span className="text-xs text-grid-muted uppercase">
                    .{format === "excel" ? "xls" : format}
                  </span>
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

// Export utilities for external use
export { exportToJSON, exportToCSV, exportToExcel, downloadFile };

export default ExportButton;
