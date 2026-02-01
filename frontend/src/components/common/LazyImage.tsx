/**
 * LazyImage - 图片懒加载组件
 *
 * 使用 IntersectionObserver 实现图片懒加载，
 * 支持占位符、加载状态、错误处理。
 */

import React, { useCallback, useEffect, useRef, useState } from "react";

// ============================================
// Types
// ============================================

export interface LazyImageProps extends React.ImgHTMLAttributes<HTMLImageElement> {
  /** Image source URL */
  src: string;
  /** Alternative text */
  alt: string;
  /** Placeholder image or element while loading */
  placeholder?: React.ReactNode;
  /** Error fallback image or element */
  errorFallback?: React.ReactNode;
  /** Root margin for intersection observer */
  rootMargin?: string;
  /** Threshold for intersection observer */
  threshold?: number;
  /** Callback when image starts loading */
  onLoadStart?: () => void;
  /** Callback when image finishes loading */
  onLoadComplete?: () => void;
  /** Callback when image fails to load */
  onLoadError?: (error: Error) => void;
  /** Whether to fade in on load */
  fadeIn?: boolean;
  /** Fade duration in ms */
  fadeDuration?: number;
  /** Blur placeholder effect */
  blurPlaceholder?: boolean;
}

type LoadState = "idle" | "loading" | "loaded" | "error";

// ============================================
// Default Placeholder
// ============================================

function DefaultPlaceholder({ className }: { className?: string }) {
  return (
    <div
      className={`bg-grid-hover animate-pulse flex items-center justify-center ${className || ""}`}
      style={{ minHeight: 100 }}
    >
      <svg
        className="w-8 h-8 text-grid-text-secondary/30"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={1.5}
          d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"
        />
      </svg>
    </div>
  );
}

function DefaultErrorFallback({ className }: { className?: string }) {
  return (
    <div
      className={`bg-red-50 flex items-center justify-center ${className || ""}`}
      style={{ minHeight: 100 }}
    >
      <svg
        className="w-8 h-8 text-red-300"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={1.5}
          d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
        />
      </svg>
    </div>
  );
}

// ============================================
// LazyImage Component
// ============================================

/**
 * Lazy loading image component with IntersectionObserver
 *
 * @example
 * ```tsx
 * <LazyImage
 *   src="/images/photo.jpg"
 *   alt="Photo"
 *   className="w-full h-48 object-cover rounded-lg"
 *   fadeIn
 * />
 * ```
 */
export function LazyImage({
  src,
  alt,
  placeholder,
  errorFallback,
  rootMargin = "100px",
  threshold = 0,
  onLoadStart,
  onLoadComplete,
  onLoadError,
  fadeIn = true,
  fadeDuration = 300,
  blurPlaceholder = false,
  className = "",
  style,
  ...imgProps
}: LazyImageProps) {
  const [loadState, setLoadState] = useState<LoadState>("idle");
  const [isInView, setIsInView] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const imgRef = useRef<HTMLImageElement>(null);

  // Intersection Observer
  useEffect(() => {
    const element = containerRef.current;
    if (!element) return;

    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setIsInView(true);
          observer.disconnect();
        }
      },
      { rootMargin, threshold }
    );

    observer.observe(element);

    return () => observer.disconnect();
  }, [rootMargin, threshold]);

  // Load image when in view
  useEffect(() => {
    if (!isInView || loadState !== "idle") return;

    setLoadState("loading");
    onLoadStart?.();

    const img = new Image();
    img.src = src;

    img.onload = () => {
      setLoadState("loaded");
      onLoadComplete?.();
    };

    img.onerror = () => {
      setLoadState("error");
      onLoadError?.(new Error(`Failed to load image: ${src}`));
    };
  }, [isInView, src, loadState, onLoadStart, onLoadComplete, onLoadError]);

  // Render placeholder
  const renderPlaceholder = useCallback(() => {
    if (placeholder) {
      return placeholder;
    }
    return <DefaultPlaceholder className={className} />;
  }, [placeholder, className]);

  // Render error fallback
  const renderError = useCallback(() => {
    if (errorFallback) {
      return errorFallback;
    }
    return <DefaultErrorFallback className={className} />;
  }, [errorFallback, className]);

  return (
    <div
      ref={containerRef}
      className={`relative overflow-hidden ${className}`}
      style={style}
    >
      {/* Placeholder / Loading state */}
      {(loadState === "idle" || loadState === "loading") && (
        <div
          className={`absolute inset-0 transition-opacity ${
            blurPlaceholder ? "backdrop-blur-sm" : ""
          }`}
          style={{
            opacity: loadState === "loading" ? 0.7 : 1,
          }}
        >
          {renderPlaceholder()}
        </div>
      )}

      {/* Error state */}
      {loadState === "error" && renderError()}

      {/* Actual image */}
      {loadState === "loaded" && (
        <img
          ref={imgRef}
          src={src}
          alt={alt}
          className={`w-full h-full ${className}`}
          style={{
            ...style,
            opacity: fadeIn ? 0 : 1,
            transition: fadeIn ? `opacity ${fadeDuration}ms ease-in-out` : undefined,
          }}
          onLoad={(e) => {
            if (fadeIn) {
              (e.target as HTMLImageElement).style.opacity = "1";
            }
          }}
          {...imgProps}
        />
      )}
    </div>
  );
}

// ============================================
// useLazyImage Hook
// ============================================

export interface UseLazyImageOptions {
  /** Root margin for intersection observer */
  rootMargin?: string;
  /** Threshold for intersection observer */
  threshold?: number;
}

export interface UseLazyImageResult {
  /** Ref to attach to the container element */
  ref: React.RefObject<HTMLDivElement>;
  /** Whether the element is in viewport */
  isInView: boolean;
  /** Current load state */
  loadState: LoadState;
  /** Trigger loading manually */
  load: () => void;
}

/**
 * Hook for custom lazy loading implementations
 *
 * @example
 * ```tsx
 * function CustomLazyImage({ src }: { src: string }) {
 *   const { ref, isInView, loadState } = useLazyImage();
 *
 *   return (
 *     <div ref={ref}>
 *       {loadState === 'loaded' ? (
 *         <img src={src} alt="..." />
 *       ) : (
 *         <Placeholder />
 *       )}
 *     </div>
 *   );
 * }
 * ```
 */
export function useLazyImage(
  src: string,
  options: UseLazyImageOptions = {}
): UseLazyImageResult {
  const { rootMargin = "100px", threshold = 0 } = options;

  const ref = useRef<HTMLDivElement>(null);
  const [isInView, setIsInView] = useState(false);
  const [loadState, setLoadState] = useState<LoadState>("idle");

  // Intersection Observer
  useEffect(() => {
    const element = ref.current;
    if (!element) return;

    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setIsInView(true);
          observer.disconnect();
        }
      },
      { rootMargin, threshold }
    );

    observer.observe(element);

    return () => observer.disconnect();
  }, [rootMargin, threshold]);

  // Load image when in view
  useEffect(() => {
    if (!isInView || loadState !== "idle") return;

    setLoadState("loading");

    const img = new Image();
    img.src = src;

    img.onload = () => setLoadState("loaded");
    img.onerror = () => setLoadState("error");
  }, [isInView, src, loadState]);

  const load = useCallback(() => {
    if (loadState === "idle") {
      setIsInView(true);
    }
  }, [loadState]);

  return { ref, isInView, loadState, load };
}

export default LazyImage;
