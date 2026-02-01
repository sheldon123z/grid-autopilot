import React, { ReactNode } from "react";
import { ChevronRight } from "lucide-react";

interface PageHeaderProps {
  icon?: ReactNode;
  title: string;
  subtitle?: string;
  badge?: {
    text: string;
    variant?: "accent" | "success" | "warning" | "danger" | "info";
  };
  actions?: ReactNode;
  breadcrumbs?: { label: string; href?: string }[];
  platform?: "gmcp" | "isdp" | "fcds";
}

const platformColors = {
  gmcp: "from-cyan-500/20 to-teal-500/20 border-cyan-500/30",
  isdp: "from-purple-500/20 to-violet-500/20 border-purple-500/30",
  fcds: "from-pink-500/20 to-rose-500/20 border-pink-500/30",
};

const platformAccents = {
  gmcp: "text-cyan-400",
  isdp: "text-purple-400",
  fcds: "text-pink-400",
};

const badgeVariants = {
  accent: "bg-cyan-500/20 text-cyan-400 border-cyan-500/30",
  success: "bg-green-500/20 text-green-400 border-green-500/30",
  warning: "bg-yellow-500/20 text-yellow-400 border-yellow-500/30",
  danger: "bg-red-500/20 text-red-400 border-red-500/30",
  info: "bg-blue-500/20 text-blue-400 border-blue-500/30",
};

export function PageHeader({
  icon,
  title,
  subtitle,
  badge,
  actions,
  breadcrumbs,
  platform = "gmcp",
}: PageHeaderProps) {
  return (
    <div className="mb-6 animate-slide-up">
      {/* Breadcrumbs */}
      {breadcrumbs && breadcrumbs.length > 0 && (
        <nav className="flex items-center gap-1.5 text-xs text-grid-muted mb-4">
          {breadcrumbs.map((crumb, index) => (
            <span key={index} className="flex items-center gap-1.5">
              {index > 0 && <ChevronRight className="w-3 h-3" />}
              {crumb.href ? (
                <a
                  href={crumb.href}
                  className="hover:text-grid-text transition-colors"
                >
                  {crumb.label}
                </a>
              ) : (
                <span className={index === breadcrumbs.length - 1 ? "text-grid-text font-medium" : ""}>
                  {crumb.label}
                </span>
              )}
            </span>
          ))}
        </nav>
      )}

      {/* Main Header */}
      <div
        className={`
          panel-elevated p-6 rounded-2xl
          bg-gradient-to-r ${platformColors[platform]}
          border
        `}
      >
        <div className="flex items-start justify-between gap-6">
          {/* Left: Icon + Title */}
          <div className="flex items-start gap-4">
            {icon && (
              <div
                className={`
                  w-14 h-14 rounded-xl flex items-center justify-center
                  bg-gradient-to-br ${platformColors[platform]}
                  border border-white/10 shadow-lg
                  ${platformAccents[platform]}
                `}
              >
                <span className="text-2xl">{icon}</span>
              </div>
            )}
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-3 mb-1">
                <h1 className="text-2xl font-display font-bold text-grid-text tracking-wide">
                  {title}
                </h1>
                {badge && (
                  <span
                    className={`
                      px-2.5 py-1 rounded-lg text-xs font-mono font-semibold
                      border ${badgeVariants[badge.variant || "accent"]}
                    `}
                  >
                    {badge.text}
                  </span>
                )}
              </div>
              {subtitle && (
                <p className="text-sm text-grid-muted leading-relaxed">
                  {subtitle}
                </p>
              )}
            </div>
          </div>

          {/* Right: Actions */}
          {actions && (
            <div className="flex items-center gap-3 flex-shrink-0">
              {actions}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default PageHeader;
