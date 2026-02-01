// ============================================
// Grid AutoPilot - Mobile Detection Hooks
// ============================================

import { useState, useEffect, useCallback } from "react";

// ============================================
// Breakpoint Constants
// ============================================

export const BREAKPOINTS = {
  xs: 0,
  sm: 640,
  md: 768,
  lg: 1024,
  xl: 1280,
  "2xl": 1536,
} as const;

export type Breakpoint = keyof typeof BREAKPOINTS;

// ============================================
// useMediaQuery Hook
// ============================================

/**
 * Custom hook for responsive design using media queries
 * @param query - CSS media query string
 * @returns boolean indicating if the media query matches
 */
export function useMediaQuery(query: string): boolean {
  const [matches, setMatches] = useState(() => {
    if (typeof window !== "undefined") {
      return window.matchMedia(query).matches;
    }
    return false;
  });

  useEffect(() => {
    if (typeof window === "undefined") return;

    const mediaQuery = window.matchMedia(query);
    setMatches(mediaQuery.matches);

    const handler = (event: MediaQueryListEvent) => {
      setMatches(event.matches);
    };

    // Modern browsers
    if (mediaQuery.addEventListener) {
      mediaQuery.addEventListener("change", handler);
      return () => mediaQuery.removeEventListener("change", handler);
    }
    // Legacy browsers
    mediaQuery.addListener(handler);
    return () => mediaQuery.removeListener(handler);
  }, [query]);

  return matches;
}

// ============================================
// useBreakpoint Hook
// ============================================

/**
 * Get current breakpoint based on window width
 */
export function useBreakpoint(): Breakpoint {
  const [breakpoint, setBreakpoint] = useState<Breakpoint>("lg");

  useEffect(() => {
    if (typeof window === "undefined") return;

    const updateBreakpoint = () => {
      const width = window.innerWidth;
      if (width < BREAKPOINTS.sm) {
        setBreakpoint("xs");
      } else if (width < BREAKPOINTS.md) {
        setBreakpoint("sm");
      } else if (width < BREAKPOINTS.lg) {
        setBreakpoint("md");
      } else if (width < BREAKPOINTS.xl) {
        setBreakpoint("lg");
      } else if (width < BREAKPOINTS["2xl"]) {
        setBreakpoint("xl");
      } else {
        setBreakpoint("2xl");
      }
    };

    updateBreakpoint();
    window.addEventListener("resize", updateBreakpoint);
    return () => window.removeEventListener("resize", updateBreakpoint);
  }, []);

  return breakpoint;
}

// ============================================
// useMobile Hook
// ============================================

interface MobileState {
  isMobile: boolean;
  isTablet: boolean;
  isDesktop: boolean;
  isTouchDevice: boolean;
  isPortrait: boolean;
  isLandscape: boolean;
  breakpoint: Breakpoint;
  screenWidth: number;
  screenHeight: number;
}

/**
 * Comprehensive mobile detection hook
 * @returns Object containing mobile state information
 */
export function useMobile(): MobileState {
  const isMobileQuery = useMediaQuery(`(max-width: ${BREAKPOINTS.md - 1}px)`);
  const isTabletQuery = useMediaQuery(
    `(min-width: ${BREAKPOINTS.md}px) and (max-width: ${BREAKPOINTS.lg - 1}px)`
  );
  const isPortraitQuery = useMediaQuery("(orientation: portrait)");
  const breakpoint = useBreakpoint();

  const [state, setState] = useState<{
    isTouchDevice: boolean;
    screenWidth: number;
    screenHeight: number;
  }>(() => ({
    isTouchDevice: typeof window !== "undefined" && "ontouchstart" in window,
    screenWidth: typeof window !== "undefined" ? window.innerWidth : 1024,
    screenHeight: typeof window !== "undefined" ? window.innerHeight : 768,
  }));

  useEffect(() => {
    if (typeof window === "undefined") return;

    const updateDimensions = () => {
      setState({
        isTouchDevice: "ontouchstart" in window || navigator.maxTouchPoints > 0,
        screenWidth: window.innerWidth,
        screenHeight: window.innerHeight,
      });
    };

    updateDimensions();
    window.addEventListener("resize", updateDimensions);
    window.addEventListener("orientationchange", updateDimensions);

    return () => {
      window.removeEventListener("resize", updateDimensions);
      window.removeEventListener("orientationchange", updateDimensions);
    };
  }, []);

  return {
    isMobile: isMobileQuery,
    isTablet: isTabletQuery,
    isDesktop: !isMobileQuery && !isTabletQuery,
    isTouchDevice: state.isTouchDevice,
    isPortrait: isPortraitQuery,
    isLandscape: !isPortraitQuery,
    breakpoint,
    screenWidth: state.screenWidth,
    screenHeight: state.screenHeight,
  };
}

// ============================================
// useMobileDrawer Hook
// ============================================

interface DrawerState {
  isOpen: boolean;
  open: () => void;
  close: () => void;
  toggle: () => void;
}

/**
 * Hook for managing mobile drawer state with body scroll lock
 */
export function useMobileDrawer(initialOpen = false): DrawerState {
  const [isOpen, setIsOpen] = useState(initialOpen);

  const open = useCallback(() => {
    setIsOpen(true);
    // Lock body scroll when drawer is open
    document.body.style.overflow = "hidden";
  }, []);

  const close = useCallback(() => {
    setIsOpen(false);
    // Restore body scroll when drawer is closed
    document.body.style.overflow = "";
  }, []);

  const toggle = useCallback(() => {
    if (isOpen) {
      close();
    } else {
      open();
    }
  }, [isOpen, open, close]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      document.body.style.overflow = "";
    };
  }, []);

  // Close drawer on escape key
  useEffect(() => {
    if (!isOpen) return;

    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        close();
      }
    };

    window.addEventListener("keydown", handleEscape);
    return () => window.removeEventListener("keydown", handleEscape);
  }, [isOpen, close]);

  return { isOpen, open, close, toggle };
}

// ============================================
// useSwipeGesture Hook
// ============================================

interface SwipeOptions {
  onSwipeLeft?: () => void;
  onSwipeRight?: () => void;
  onSwipeUp?: () => void;
  onSwipeDown?: () => void;
  threshold?: number;
}

/**
 * Hook for detecting swipe gestures
 */
export function useSwipeGesture(
  ref: React.RefObject<HTMLElement>,
  options: SwipeOptions
) {
  const { onSwipeLeft, onSwipeRight, onSwipeUp, onSwipeDown, threshold = 50 } =
    options;

  useEffect(() => {
    const element = ref.current;
    if (!element) return;

    let startX = 0;
    let startY = 0;

    const handleTouchStart = (e: TouchEvent) => {
      startX = e.touches[0].clientX;
      startY = e.touches[0].clientY;
    };

    const handleTouchEnd = (e: TouchEvent) => {
      const endX = e.changedTouches[0].clientX;
      const endY = e.changedTouches[0].clientY;

      const diffX = endX - startX;
      const diffY = endY - startY;

      // Check if horizontal swipe is more significant
      if (Math.abs(diffX) > Math.abs(diffY)) {
        if (diffX > threshold && onSwipeRight) {
          onSwipeRight();
        } else if (diffX < -threshold && onSwipeLeft) {
          onSwipeLeft();
        }
      } else {
        if (diffY > threshold && onSwipeDown) {
          onSwipeDown();
        } else if (diffY < -threshold && onSwipeUp) {
          onSwipeUp();
        }
      }
    };

    element.addEventListener("touchstart", handleTouchStart, { passive: true });
    element.addEventListener("touchend", handleTouchEnd, { passive: true });

    return () => {
      element.removeEventListener("touchstart", handleTouchStart);
      element.removeEventListener("touchend", handleTouchEnd);
    };
  }, [ref, onSwipeLeft, onSwipeRight, onSwipeUp, onSwipeDown, threshold]);
}

// ============================================
// Export Default
// ============================================

export default useMobile;
