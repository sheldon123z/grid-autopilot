// ============================================
// Grid AutoPilot - Platform Chat Provider
// Provides floating AI assistant for GMCP/FCDS
// ============================================

import { useState, createContext, useContext, useCallback } from "react";
import { useLocation } from "react-router-dom";
import { FloatingChatCard, FloatingChatButton } from "./FloatingChatCard";

type Platform = "gmcp" | "isdp" | "fcds" | null;

interface PlatformChatContextValue {
  isOpen: boolean;
  open: () => void;
  close: () => void;
  toggle: () => void;
  currentPlatform: Platform;
}

const PlatformChatContext = createContext<PlatformChatContextValue | null>(null);

export function usePlatformChat() {
  const context = useContext(PlatformChatContext);
  if (!context) {
    throw new Error("usePlatformChat must be used within PlatformChatProvider");
  }
  return context;
}

interface PlatformChatProviderProps {
  children: React.ReactNode;
  /** Platforms to show the floating chat button on */
  enabledPlatforms?: Platform[];
}

/**
 * Provider component that adds floating AI chat to specified platforms
 *
 * @example
 * <PlatformChatProvider enabledPlatforms={["gmcp", "fcds"]}>
 *   <App />
 * </PlatformChatProvider>
 */
export function PlatformChatProvider({
  children,
  enabledPlatforms = ["gmcp", "fcds"],
}: PlatformChatProviderProps) {
  const [isOpen, setIsOpen] = useState(false);
  const location = useLocation();

  // Determine current platform from route
  const currentPlatform: Platform = (() => {
    const path = location.pathname;
    if (path.startsWith("/gmcp")) return "gmcp";
    if (path.startsWith("/isdp")) return "isdp";
    if (path.startsWith("/fcds")) return "fcds";
    return null;
  })();

  // Check if floating chat should be shown
  const shouldShowChat = currentPlatform && enabledPlatforms.includes(currentPlatform);

  const open = useCallback(() => setIsOpen(true), []);
  const close = useCallback(() => setIsOpen(false), []);
  const toggle = useCallback(() => setIsOpen((prev) => !prev), []);

  return (
    <PlatformChatContext.Provider
      value={{ isOpen, open, close, toggle, currentPlatform }}
    >
      {children}

      {/* Only show floating chat on enabled platforms */}
      {shouldShowChat && (
        <>
          <FloatingChatButton
            onClick={toggle}
            isActive={isOpen}
            platform={currentPlatform}
          />
          <FloatingChatCard
            isOpen={isOpen}
            onClose={close}
            contextPlatform={currentPlatform}
          />
        </>
      )}
    </PlatformChatContext.Provider>
  );
}

export default PlatformChatProvider;
