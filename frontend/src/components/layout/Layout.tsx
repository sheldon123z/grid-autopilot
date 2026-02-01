// ============================================
// Grid AutoPilot - Main Layout
// ============================================

import { useEffect, useLayoutEffect, useState } from "react";
import { Outlet } from "react-router-dom";
import { motion } from "framer-motion";
import { Sidebar } from "./Sidebar";
import { Header } from "./Header";
import { MobileHeader } from "./MobileHeader";
import { MobileDrawer } from "./MobileDrawer";
import { MobileBottomNav } from "./MobileBottomNav";
import { SettingsModal } from "./SettingsModal";
import { CommandPalette } from "./CommandPalette";
import { useAppStore, useServiceStore, useAlarmStore } from "../../stores";
import { useMobile, useMobileDrawer } from "../../hooks/useMobile";

// ============================================
// Theme Application Hook
// ============================================

function useThemeEffect() {
  const theme = useAppStore((state) => state.theme);

  useLayoutEffect(() => {
    const root = document.documentElement;
    if (theme === "light") {
      root.classList.add("light");
      root.classList.remove("dark");
    } else {
      root.classList.add("dark");
      root.classList.remove("light");
    }
  }, [theme]);
}

// ============================================
// Background Effects
// ============================================

function BackgroundEffects() {
  return (
    <div className="fixed inset-0 pointer-events-none overflow-hidden z-0">
      {/* Circuit pattern background */}
      <div className="absolute inset-0 bg-circuit-pattern opacity-30 animate-grid-flow" />

      {/* Gradient overlays */}
      <div className="absolute inset-0 bg-gradient-to-br from-grid-accent/5 via-transparent to-grid-isdp/5" />
      <div className="absolute inset-0 bg-gradient-to-t from-grid-bg via-transparent to-transparent" />

      {/* Scan line effect */}
      <div
        className="
          absolute left-0 right-0 h-px bg-gradient-to-r
          from-transparent via-grid-accent/40 to-transparent
          animate-scan
        "
      />

      {/* Corner glow effects */}
      <div
        className="
          absolute -top-32 -left-32 w-96 h-96
          bg-grid-gmcp/10 rounded-full blur-3xl
        "
      />
      <div
        className="
          absolute -bottom-32 -right-32 w-96 h-96
          bg-grid-fcds/10 rounded-full blur-3xl
        "
      />
    </div>
  );
}

// ============================================
// Alarm Storm Banner
// ============================================

function AlarmStormBanner() {
  const { isAlarmStorm, stormAlarmCount } = useAlarmStore();

  if (!isAlarmStorm) return null;

  return (
    <motion.div
      initial={{ height: 0, opacity: 0 }}
      animate={{ height: "auto", opacity: 1 }}
      exit={{ height: 0, opacity: 0 }}
      className="
        bg-grid-danger/20 border-b border-grid-danger/40
        overflow-hidden
      "
    >
      <div className="flex items-center justify-center gap-3 py-2 px-4">
        <span className="relative flex h-3 w-3">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-grid-danger opacity-75" />
          <span className="relative inline-flex rounded-full h-3 w-3 bg-grid-danger" />
        </span>
        <span className="text-sm font-medium text-grid-danger">
          ALARM STORM DETECTED - {stormAlarmCount} alarms in the last minute
        </span>
      </div>
    </motion.div>
  );
}

// ============================================
// Layout Component
// ============================================

export function Layout() {
  const { sidebarCollapsed } = useAppStore();
  const { startPolling, stopPolling } = useServiceStore();
  const { connectWebSocket, disconnectWebSocket, fetchActiveAlarms, fetchCEPPatterns } =
    useAlarmStore();

  // Mobile detection
  const { isMobile, isTablet } = useMobile();
  const mobileDrawer = useMobileDrawer();

  // Apply theme to document
  useThemeEffect();

  // Initialize data fetching on mount
  useEffect(() => {
    // Start service health polling
    startPolling(30000);

    // Connect to alarm WebSocket
    connectWebSocket();

    // Fetch initial alarm data
    fetchActiveAlarms();
    fetchCEPPatterns();

    return () => {
      stopPolling();
      disconnectWebSocket();
    };
  }, []);

  // Mobile layout
  if (isMobile) {
    return (
      <div className="min-h-screen bg-grid-bg">
        {/* Background effects - simplified for mobile */}
        <div className="fixed inset-0 pointer-events-none overflow-hidden z-0">
          <div className="absolute inset-0 bg-gradient-to-br from-grid-accent/5 via-transparent to-grid-isdp/5" />
        </div>

        {/* Global modals */}
        <SettingsModal />
        <CommandPalette />

        {/* Mobile drawer navigation */}
        <MobileDrawer isOpen={mobileDrawer.isOpen} onClose={mobileDrawer.close} />

        {/* Mobile header */}
        <MobileHeader onMenuClick={mobileDrawer.open} />

        {/* Alarm storm banner */}
        <AlarmStormBanner />

        {/* Main content area */}
        <main className="relative z-10 flex-1 p-4 pb-20">
          <Outlet />
        </main>

        {/* Mobile bottom navigation */}
        <MobileBottomNav onMoreClick={mobileDrawer.open} />
      </div>
    );
  }

  // Tablet layout - sidebar collapsed by default
  if (isTablet) {
    return (
      <div className="min-h-screen bg-grid-bg">
        {/* Background effects */}
        <BackgroundEffects />

        {/* Global modals */}
        <SettingsModal />
        <CommandPalette />

        {/* Mobile drawer for tablet */}
        <MobileDrawer isOpen={mobileDrawer.isOpen} onClose={mobileDrawer.close} />

        {/* Sidebar - hidden on tablet, use drawer instead */}
        <div className="hidden lg:block">
          <Sidebar />
        </div>

        {/* Main content area */}
        <motion.div
          initial={false}
          animate={{
            marginLeft: 0,
          }}
          className="relative z-10 min-h-screen flex flex-col lg:ml-[72px]"
        >
          {/* Alarm storm banner */}
          <AlarmStormBanner />

          {/* Header with menu button for tablet */}
          <div className="lg:hidden">
            <MobileHeader onMenuClick={mobileDrawer.open} />
          </div>
          <div className="hidden lg:block">
            <Header />
          </div>

          {/* Page content */}
          <main className="flex-1 p-4 lg:p-6">
            <Outlet />
          </main>

          {/* Footer */}
          <footer className="border-t border-grid-border px-4 lg:px-6 py-3 lg:py-4">
            <div className="flex items-center justify-between text-xs text-grid-muted">
              <span>Grid AutoPilot v1.0.0</span>
              <span className="hidden sm:inline">Powered by AI-Driven Grid Intelligence</span>
            </div>
          </footer>
        </motion.div>
      </div>
    );
  }

  // Desktop layout
  return (
    <div className="min-h-screen bg-grid-bg">
      {/* Background effects */}
      <BackgroundEffects />

      {/* Global modals */}
      <SettingsModal />
      <CommandPalette />

      {/* Sidebar */}
      <Sidebar />

      {/* Main content area */}
      <motion.div
        initial={false}
        animate={{
          marginLeft: sidebarCollapsed ? 72 : 260,
        }}
        transition={{ duration: 0.3, ease: "easeInOut" }}
        className="relative z-10 min-h-screen flex flex-col"
      >
        {/* Alarm storm banner */}
        <AlarmStormBanner />

        {/* Header */}
        <Header />

        {/* Page content */}
        <main className="flex-1 p-6">
          <Outlet />
        </main>

        {/* Footer */}
        <footer className="border-t border-grid-border px-6 py-4">
          <div className="flex items-center justify-between text-xs text-grid-muted">
            <span>Grid AutoPilot v1.0.0</span>
            <span>Powered by AI-Driven Grid Intelligence</span>
          </div>
        </footer>
      </motion.div>
    </div>
  );
}

export default Layout;
