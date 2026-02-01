// ============================================
// Grid AutoPilot - Responsive Debug Overlay
// ============================================

import { useMobile } from "../../hooks/useMobile";

/**
 * Debug component to show current breakpoint and screen info
 * Only visible in development mode
 */
export function ResponsiveDebug() {
  const { isMobile, isTablet, isDesktop, breakpoint, screenWidth, screenHeight, isTouchDevice } =
    useMobile();

  if (import.meta.env.PROD) {
    return null;
  }

  return (
    <div
      className="
        fixed bottom-20 md:bottom-4 right-4 z-[9999]
        bg-grid-bg/90 backdrop-blur-md
        border border-grid-border rounded-lg
        px-3 py-2 text-xs font-mono
        shadow-elevated
      "
    >
      <div className="flex items-center gap-2 mb-1">
        <span
          className={`
            w-2 h-2 rounded-full
            ${isMobile ? "bg-grid-fcds" : isTablet ? "bg-grid-isdp" : "bg-grid-gmcp"}
          `}
        />
        <span className="font-semibold text-grid-text uppercase">
          {breakpoint}
        </span>
        <span className="text-grid-muted">
          {screenWidth}×{screenHeight}
        </span>
      </div>
      <div className="text-grid-dim">
        {isMobile && "Mobile"}
        {isTablet && "Tablet"}
        {isDesktop && "Desktop"}
        {isTouchDevice && " • Touch"}
      </div>
    </div>
  );
}

export default ResponsiveDebug;
