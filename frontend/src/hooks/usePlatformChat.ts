// ============================================
// Grid AutoPilot - Platform Chat Hook
// ============================================

import { useState, useCallback, useEffect } from "react";
import { useLocation } from "react-router-dom";

type Platform = "gmcp" | "isdp" | "fcds" | null;

interface UsePlatformChatReturn {
  /** Whether the floating chat is open */
  isOpen: boolean;
  /** Open the floating chat */
  open: () => void;
  /** Close the floating chat */
  close: () => void;
  /** Toggle the floating chat */
  toggle: () => void;
  /** Current platform based on route */
  currentPlatform: Platform;
}

/**
 * Hook to manage platform-aware floating chat
 *
 * @example
 * function GMCPPage() {
 *   const { isOpen, toggle, currentPlatform } = usePlatformChat();
 *
 *   return (
 *     <>
 *       <FloatingChatButton onClick={toggle} platform={currentPlatform} />
 *       <FloatingChatCard isOpen={isOpen} onClose={() => close()} contextPlatform={currentPlatform} />
 *     </>
 *   );
 * }
 */
export function usePlatformChat(): UsePlatformChatReturn {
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

  // Close chat when navigating to different platform
  useEffect(() => {
    // Optionally keep chat open across navigation
    // setIsOpen(false);
  }, [currentPlatform]);

  const open = useCallback(() => setIsOpen(true), []);
  const close = useCallback(() => setIsOpen(false), []);
  const toggle = useCallback(() => setIsOpen((prev) => !prev), []);

  return {
    isOpen,
    open,
    close,
    toggle,
    currentPlatform,
  };
}

export default usePlatformChat;
