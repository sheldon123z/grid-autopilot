// ============================================
// Lazy Image Component
// ============================================
// Optimized image loading with intersection observer,
// placeholder, blur-up effect, and error handling

import React, { useState, useCallback, useRef, useEffect, memo } from "react";
import { useLazyImage, useLazyLoad } from "../../hooks/useLazyLoad";

// ============================================
// Types
// ============================================

export interface LazyImageProps extends Omit<React.ImgHTMLAttributes<HTMLImageElement>, "loading"> {
  /** Image source URL */
  src: string;
  /** Alt text (required for accessibility) */
  alt: string;
  /** Placeholder image or color */
  placeholder?: string;
  /** Whether to show blur-up effect */
  blurUp?: boolean;
  /** Width for aspect ratio calculation */
  width?: number;
  /** Height for aspect ratio calculation */
  height?: number;
  /** Fallback image on error */
  fallbackSrc?: string;
  /** Root margin for intersection observer */
  rootMargin?: string;
  /** Loading strategy: lazy (default), eager, or auto */
  loadingStrategy?: "lazy" | "eager" | "auto";
  /** Callback when image loads */
  onLoadComplete?: () => void;
  /** Callback on error */
  onLoadError?: (error: Error) => void;
  /** Container className */
  containerClassName?: string;
  /** Whether to show loading skeleton */
  showSkeleton?: boolean;
}

// ============================================
// Placeholder SVGs
// ============================================

const TRANSPARENT_PIXEL =
  "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7";

const generatePlaceholderSvg = (width: number, height: number, bgColor = "#1a1a2e"): string => {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}"><rect fill="${bgColor}" width="${width}" height="${height}"/></svg>`;
  return `data:image/svg+xml,${encodeURIComponent(svg)}`;
};

// ============================================
// Lazy Image Component
// ============================================

export const LazyImage = memo(function LazyImage({
  src,
  alt,
  placeholder,
  blurUp = true,
  width,
  height,
  fallbackSrc,
  rootMargin = "200px",
  loadingStrategy = "lazy",
  onLoadComplete,
  onLoadError,
  containerClassName = "",
  showSkeleton = true,
  className = "",
  style,
  ...props
}: LazyImageProps) {
  const [isLoaded, setIsLoaded] = useState(false);
  const [hasError, setHasError] = useState(false);
  const [currentSrc, setCurrentSrc] = useState<string>(
    placeholder || (width && height ? generatePlaceholderSvg(width, height) : TRANSPARENT_PIXEL)
  );

  const imgRef = useRef<HTMLImageElement>(null);
  const observerRef = useRef<IntersectionObserver | null>(null);

  // Determine if we should lazy load
  const shouldLazyLoad = loadingStrategy === "lazy" || (loadingStrategy === "auto" && typeof window !== "undefined");

  const loadImage = useCallback(() => {
    const img = new Image();

    img.onload = () => {
      setCurrentSrc(src);
      setIsLoaded(true);
      setHasError(false);
      onLoadComplete?.();
    };

    img.onerror = () => {
      const error = new Error(`Failed to load image: ${src}`);
      setHasError(true);

      if (fallbackSrc) {
        setCurrentSrc(fallbackSrc);
      }

      onLoadError?.(error);
    };

    img.src = src;
  }, [src, fallbackSrc, onLoadComplete, onLoadError]);

  // Set up intersection observer for lazy loading
  useEffect(() => {
    if (!shouldLazyLoad || isLoaded || !imgRef.current) {
      if (!shouldLazyLoad && !isLoaded) {
        loadImage();
      }
      return;
    }

    observerRef.current = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            loadImage();
            observerRef.current?.disconnect();
          }
        });
      },
      { rootMargin }
    );

    observerRef.current.observe(imgRef.current);

    return () => {
      observerRef.current?.disconnect();
    };
  }, [shouldLazyLoad, isLoaded, loadImage, rootMargin]);

  // Calculate aspect ratio padding
  const aspectRatioPadding =
    width && height ? `${(height / width) * 100}%` : undefined;

  const imageClassName = [
    className,
    "transition-opacity duration-300",
    isLoaded ? "opacity-100" : "opacity-0",
    blurUp && !isLoaded ? "blur-sm scale-105" : "",
  ]
    .filter(Boolean)
    .join(" ");

  // Simple image without container
  if (!aspectRatioPadding && !showSkeleton) {
    return (
      <img
        ref={imgRef}
        src={currentSrc}
        alt={alt}
        className={imageClassName}
        style={style}
        {...props}
      />
    );
  }

  return (
    <div
      className={`relative overflow-hidden ${containerClassName}`}
      style={aspectRatioPadding ? { paddingBottom: aspectRatioPadding } : undefined}
    >
      {/* Skeleton loader */}
      {showSkeleton && !isLoaded && !hasError && (
        <div className="absolute inset-0 bg-grid-panel animate-pulse" />
      )}

      {/* Error state */}
      {hasError && !fallbackSrc && (
        <div className="absolute inset-0 bg-grid-panel flex items-center justify-center">
          <div className="text-grid-muted text-sm text-center p-4">
            <svg
              className="w-8 h-8 mx-auto mb-2 opacity-50"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"
              />
            </svg>
            <span>Image unavailable</span>
          </div>
        </div>
      )}

      {/* Actual image */}
      <img
        ref={imgRef}
        src={currentSrc}
        alt={alt}
        className={`${imageClassName} ${aspectRatioPadding ? "absolute inset-0 w-full h-full object-cover" : ""}`}
        style={style}
        {...props}
      />
    </div>
  );
});

// ============================================
// Background Image Component
// ============================================

export interface LazyBackgroundProps extends React.HTMLAttributes<HTMLDivElement> {
  /** Background image URL */
  src: string;
  /** Placeholder image or color */
  placeholder?: string;
  /** Root margin for intersection observer */
  rootMargin?: string;
  /** Background size (default: cover) */
  backgroundSize?: string;
  /** Background position (default: center) */
  backgroundPosition?: string;
}

export const LazyBackground = memo(function LazyBackground({
  src,
  placeholder = "#1a1a2e",
  rootMargin = "200px",
  backgroundSize = "cover",
  backgroundPosition = "center",
  className = "",
  style,
  children,
  ...props
}: LazyBackgroundProps) {
  const [isLoaded, setIsLoaded] = useState(false);
  const [currentSrc, setCurrentSrc] = useState<string | null>(null);

  const { ref, isVisible } = useLazyLoad<HTMLDivElement>({ rootMargin });

  useEffect(() => {
    if (!isVisible || isLoaded) return;

    const img = new Image();
    img.onload = () => {
      setCurrentSrc(src);
      setIsLoaded(true);
    };
    img.src = src;
  }, [isVisible, src, isLoaded]);

  const backgroundStyle: React.CSSProperties = {
    ...style,
    backgroundImage: currentSrc ? `url(${currentSrc})` : undefined,
    backgroundColor: !currentSrc ? placeholder : undefined,
    backgroundSize,
    backgroundPosition,
    transition: "background-image 0.3s ease-in-out",
  };

  return (
    <div ref={ref} className={className} style={backgroundStyle} {...props}>
      {children}
    </div>
  );
});

// ============================================
// Image Gallery with Lazy Loading
// ============================================

export interface LazyGalleryProps {
  /** Array of image sources */
  images: Array<{ src: string; alt: string; width?: number; height?: number }>;
  /** Number of columns (default: 3) */
  columns?: number;
  /** Gap between images in pixels (default: 16) */
  gap?: number;
  /** Callback when image is clicked */
  onImageClick?: (index: number) => void;
  /** Container className */
  className?: string;
}

export const LazyGallery = memo(function LazyGallery({
  images,
  columns = 3,
  gap = 16,
  onImageClick,
  className = "",
}: LazyGalleryProps) {
  return (
    <div
      className={`grid ${className}`}
      style={{
        gridTemplateColumns: `repeat(${columns}, 1fr)`,
        gap: `${gap}px`,
      }}
    >
      {images.map((image, index) => (
        <button
          key={index}
          onClick={() => onImageClick?.(index)}
          className="relative overflow-hidden rounded-lg focus:outline-none focus:ring-2 focus:ring-grid-accent"
        >
          <LazyImage
            src={image.src}
            alt={image.alt}
            width={image.width}
            height={image.height}
            containerClassName="aspect-square"
            className="object-cover w-full h-full hover:scale-105 transition-transform duration-300"
          />
        </button>
      ))}
    </div>
  );
});

// ============================================
// Responsive Image with srcset Support
// ============================================

export interface ResponsiveImageProps extends Omit<LazyImageProps, "src"> {
  /** Default image source */
  src: string;
  /** Srcset for responsive images */
  srcSet?: string;
  /** Sizes attribute */
  sizes?: string;
}

export const ResponsiveImage = memo(function ResponsiveImage({
  src,
  srcSet,
  sizes,
  ...props
}: ResponsiveImageProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [isLoaded, setIsLoaded] = useState(false);

  const { ref, isVisible } = useLazyLoad<HTMLDivElement>({
    rootMargin: props.rootMargin,
  });

  useEffect(() => {
    if (!isVisible || isLoaded) return;

    const img = new Image();

    img.onload = () => setIsLoaded(true);

    if (srcSet) {
      img.srcset = srcSet;
    }
    if (sizes) {
      img.sizes = sizes;
    }
    img.src = src;
  }, [isVisible, src, srcSet, sizes, isLoaded]);

  return (
    <div
      ref={(el) => {
        (containerRef as React.MutableRefObject<HTMLDivElement | null>).current = el;
        ref(el);
      }}
    >
      <LazyImage
        {...props}
        src={isLoaded ? src : (props.placeholder || TRANSPARENT_PIXEL)}
      />
    </div>
  );
});

export default LazyImage;
