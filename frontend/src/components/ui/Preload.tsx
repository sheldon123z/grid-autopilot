// ============================================
// Preload Component and Utilities
// ============================================
// Adds link rel="preload" hints for critical resources

import { useEffect, memo } from "react";
import { preloadManager } from "../../hooks/useLazyLoad";

// ============================================
// Types
// ============================================

export type PreloadAs = "script" | "style" | "font" | "image" | "fetch" | "document" | "audio" | "video";

export interface PreloadLinkProps {
  /** Resource URL */
  href: string;
  /** Resource type */
  as: PreloadAs;
  /** MIME type (required for fonts) */
  type?: string;
  /** Cross-origin setting */
  crossOrigin?: "anonymous" | "use-credentials";
  /** Media query */
  media?: string;
}

export interface PrefetchLinkProps {
  /** Resource URL */
  href: string;
  /** Resource type */
  as?: PreloadAs;
}

// ============================================
// Preload Link Component
// ============================================

/**
 * Renders a preload link in the document head
 * Use for critical resources that are needed immediately
 */
export const PreloadLink = memo(function PreloadLink({
  href,
  as,
  type,
  crossOrigin,
  media,
}: PreloadLinkProps) {
  useEffect(() => {
    if (typeof document === "undefined") return;

    // Check if link already exists
    const existingLink = document.querySelector(
      `link[rel="preload"][href="${href}"]`
    );
    if (existingLink) return;

    const link = document.createElement("link");
    link.rel = "preload";
    link.href = href;
    link.as = as;

    if (type) link.type = type;
    if (crossOrigin) link.crossOrigin = crossOrigin;
    if (media) link.media = media;

    document.head.appendChild(link);

    return () => {
      // Don't remove preload links on unmount as they may still be useful
    };
  }, [href, as, type, crossOrigin, media]);

  return null;
});

// ============================================
// Prefetch Link Component
// ============================================

/**
 * Renders a prefetch link in the document head
 * Use for resources that may be needed in the near future
 */
export const PrefetchLink = memo(function PrefetchLink({
  href,
  as,
}: PrefetchLinkProps) {
  useEffect(() => {
    if (typeof document === "undefined") return;

    // Check if link already exists
    const existingLink = document.querySelector(
      `link[rel="prefetch"][href="${href}"]`
    );
    if (existingLink) return;

    const link = document.createElement("link");
    link.rel = "prefetch";
    link.href = href;
    if (as) link.as = as;

    document.head.appendChild(link);

    return () => {
      // Don't remove prefetch links on unmount
    };
  }, [href, as]);

  return null;
});

// ============================================
// Preconnect Link Component
// ============================================

export interface PreconnectLinkProps {
  /** Origin URL (e.g., https://api.example.com) */
  origin: string;
  /** Cross-origin setting */
  crossOrigin?: "anonymous" | "use-credentials";
}

/**
 * Renders a preconnect link to establish early connection to an origin
 */
export const PreconnectLink = memo(function PreconnectLink({
  origin,
  crossOrigin = "anonymous",
}: PreconnectLinkProps) {
  useEffect(() => {
    if (typeof document === "undefined") return;

    // Check if link already exists
    const existingLink = document.querySelector(
      `link[rel="preconnect"][href="${origin}"]`
    );
    if (existingLink) return;

    const link = document.createElement("link");
    link.rel = "preconnect";
    link.href = origin;
    link.crossOrigin = crossOrigin;

    // Also add dns-prefetch as fallback
    const dnsLink = document.createElement("link");
    dnsLink.rel = "dns-prefetch";
    dnsLink.href = origin;

    document.head.appendChild(link);
    document.head.appendChild(dnsLink);
  }, [origin, crossOrigin]);

  return null;
});

// ============================================
// Critical Resources Preloader
// ============================================

export interface CriticalResourcesProps {
  /** Font URLs to preload */
  fonts?: Array<{ href: string; type?: string }>;
  /** Script URLs to preload */
  scripts?: string[];
  /** Style URLs to preload */
  styles?: string[];
  /** Image URLs to preload */
  images?: string[];
  /** Origins to preconnect */
  origins?: string[];
}

/**
 * Preloads critical resources for the page
 */
export const CriticalResources = memo(function CriticalResources({
  fonts = [],
  scripts = [],
  styles = [],
  images = [],
  origins = [],
}: CriticalResourcesProps) {
  return (
    <>
      {/* Preconnect to origins */}
      {origins.map((origin) => (
        <PreconnectLink key={origin} origin={origin} />
      ))}

      {/* Preload fonts */}
      {fonts.map(({ href, type }) => (
        <PreloadLink
          key={href}
          href={href}
          as="font"
          type={type || "font/woff2"}
          crossOrigin="anonymous"
        />
      ))}

      {/* Preload scripts */}
      {scripts.map((href) => (
        <PreloadLink key={href} href={href} as="script" />
      ))}

      {/* Preload styles */}
      {styles.map((href) => (
        <PreloadLink key={href} href={href} as="style" />
      ))}

      {/* Preload images */}
      {images.map((href) => (
        <PreloadLink key={href} href={href} as="image" />
      ))}
    </>
  );
});

// ============================================
// Route Preloader Component
// ============================================

export interface RoutePreloaderProps {
  /** Routes to prefetch */
  routes: Array<{
    /** Import function for the component */
    importFn: () => Promise<unknown>;
    /** Unique key for the route */
    key: string;
  }>;
  /** Delay before starting prefetch (ms) */
  delay?: number;
}

/**
 * Prefetches route components after initial page load
 */
export const RoutePreloader = memo(function RoutePreloader({
  routes,
  delay = 2000,
}: RoutePreloaderProps) {
  useEffect(() => {
    const timer = setTimeout(() => {
      routes.forEach(({ importFn, key }) => {
        preloadManager.preloadModule(importFn, key);
      });
    }, delay);

    return () => clearTimeout(timer);
  }, [routes, delay]);

  return null;
});

// ============================================
// Module Preload on Idle
// ============================================

/**
 * Preloads modules during browser idle time
 */
export function preloadOnIdle(
  modules: Array<{ importFn: () => Promise<unknown>; key: string }>
): void {
  if (typeof window === "undefined") return;

  const callback = () => {
    modules.forEach(({ importFn, key }) => {
      preloadManager.preloadModule(importFn, key);
    });
  };

  if ("requestIdleCallback" in window) {
    (window as any).requestIdleCallback(callback, { timeout: 5000 });
  } else {
    // Fallback for browsers without requestIdleCallback
    setTimeout(callback, 2000);
  }
}

// ============================================
// Grid AutoPilot Critical Resources
// ============================================

/**
 * Default critical resources for Grid AutoPilot
 */
export const GridAutoPilotCriticalResources = memo(function GridAutoPilotCriticalResources() {
  return (
    <CriticalResources
      origins={[
        // Add API origins if external
      ]}
      fonts={[
        // Add critical font URLs
      ]}
      styles={[
        // Add critical CSS URLs
      ]}
    />
  );
});

// ============================================
// 3D Resources Preloader
// ============================================

/**
 * Preloads 3D-related resources when user is likely to visit Digital Twin page
 */
export const Preload3DResources = memo(function Preload3DResources() {
  useEffect(() => {
    // Preload three.js and related modules on idle
    preloadOnIdle([
      {
        importFn: () => import("three"),
        key: "three",
      },
      {
        importFn: () => import("@react-three/fiber"),
        key: "react-three-fiber",
      },
      {
        importFn: () => import("@react-three/drei"),
        key: "react-three-drei",
      },
    ]);
  }, []);

  return null;
});

export default CriticalResources;
