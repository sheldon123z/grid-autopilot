import { TemplateProps } from "../types";

/**
 * Table data structure
 */
interface TableData {
  title?: string;
  columns: Array<{
    key: string;
    label: string;
    align?: "left" | "center" | "right";
    width?: string;
  }>;
  rows: Array<Record<string, string | number | boolean>>;
  striped?: boolean;
  highlightRow?: (row: Record<string, unknown>, index: number) => boolean;
}

/**
 * Template for displaying tabular data
 * Supports column configuration and row highlighting
 */
export function TableTemplate({
  data,
  className = "",
}: TemplateProps<TableData>) {
  const alignmentClass = {
    left: "text-left",
    center: "text-center",
    right: "text-right",
  };

  return (
    <div
      className={`
        panel rounded-lg border border-grid-border/50
        bg-grid-panel/60 overflow-hidden
        ${className}
      `}
    >
      {/* Title */}
      {data.title && (
        <div className="px-4 py-3 border-b border-grid-border/30">
          <h3 className="text-sm font-semibold text-grid-text">
            {data.title}
          </h3>
        </div>
      )}

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full">
          {/* Header */}
          <thead>
            <tr className="bg-grid-surface/30 border-b border-grid-border/30">
              {data.columns.map((col) => (
                <th
                  key={col.key}
                  className={`
                    px-4 py-2.5 text-2xs font-mono uppercase tracking-wider
                    text-grid-muted
                    ${alignmentClass[col.align || "left"]}
                  `}
                  style={col.width ? { width: col.width } : undefined}
                >
                  {col.label}
                </th>
              ))}
            </tr>
          </thead>

          {/* Body */}
          <tbody>
            {data.rows.map((row, rowIndex) => {
              const isHighlighted = data.highlightRow?.(row, rowIndex) ?? false;

              return (
                <tr
                  key={rowIndex}
                  className={`
                    border-b border-grid-border/20 last:border-b-0
                    transition-colors duration-150
                    ${
                      isHighlighted
                        ? "bg-cyan-500/10 border-cyan-500/20"
                        : data.striped && rowIndex % 2 === 1
                          ? "bg-grid-surface/10"
                          : ""
                    }
                    hover:bg-grid-surface/30
                  `}
                >
                  {data.columns.map((col) => (
                    <td
                      key={col.key}
                      className={`
                        px-4 py-2.5 text-sm font-mono
                        ${isHighlighted ? "text-cyan-400" : "text-grid-text"}
                        ${alignmentClass[col.align || "left"]}
                      `}
                    >
                      {String(row[col.key] ?? "-")}
                    </td>
                  ))}
                </tr>
              );
            })}
          </tbody>
        </table>

        {/* Empty State */}
        {data.rows.length === 0 && (
          <div className="px-4 py-8 text-center">
            <p className="text-sm text-grid-muted font-mono">No data available</p>
          </div>
        )}
      </div>
    </div>
  );
}

export default TableTemplate;
