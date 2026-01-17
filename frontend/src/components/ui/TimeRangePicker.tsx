/**
 * TimeRangePicker - Date range picker with presets and real-time toggle
 *
 * Features:
 * - Preset ranges (last 1h, 24h, 7d, 30d)
 * - Custom date range input
 * - Real-time toggle
 * - i18n support
 * - Keyboard navigation
 */

import React, { useState, useRef, useEffect, useCallback, useMemo } from "react";
import {
  Calendar,
  Clock,
  ChevronDown,
  Check,
  Radio,
  Zap,
} from "lucide-react";
import { useLocale } from "../../hooks/useLocale";

// ============ Types ============

export interface TimeRange {
  start: Date;
  end: Date;
}

export type PresetKey = "1h" | "6h" | "24h" | "7d" | "30d" | "custom";

export interface TimeRangePickerProps {
  /** Current time range value */
  value?: TimeRange;
  /** Callback when range changes */
  onChange?: (range: TimeRange, preset: PresetKey) => void;
  /** Enable real-time mode toggle */
  showRealTime?: boolean;
  /** Real-time mode state */
  realTime?: boolean;
  /** Real-time toggle callback */
  onRealTimeChange?: (enabled: boolean) => void;
  /** Available presets (default: all) */
  presets?: PresetKey[];
  /** Custom preset labels */
  presetLabels?: Partial<Record<PresetKey, string>>;
  /** Min selectable date */
  minDate?: Date;
  /** Max selectable date */
  maxDate?: Date;
  /** Additional className */
  className?: string;
  /** Disabled state */
  disabled?: boolean;
  /** Size variant */
  size?: "sm" | "md";
}

// ============ Helper Functions ============

function getPresetRange(preset: PresetKey): TimeRange {
  const now = new Date();
  const end = new Date(now);
  let start: Date;

  switch (preset) {
    case "1h":
      start = new Date(now.getTime() - 60 * 60 * 1000);
      break;
    case "6h":
      start = new Date(now.getTime() - 6 * 60 * 60 * 1000);
      break;
    case "24h":
      start = new Date(now.getTime() - 24 * 60 * 60 * 1000);
      break;
    case "7d":
      start = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
      break;
    case "30d":
      start = new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000);
      break;
    default:
      start = new Date(now.getTime() - 24 * 60 * 60 * 1000);
  }

  return { start, end };
}

function formatDate(date: Date): string {
  return date.toISOString().slice(0, 16); // YYYY-MM-DDTHH:mm format
}

function formatDisplayDate(date: Date, locale: string): string {
  return date.toLocaleString(locale === "zh-CN" ? "zh-CN" : "en-US", {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

// ============ Component ============

const DEFAULT_PRESETS: PresetKey[] = ["1h", "6h", "24h", "7d", "30d"];

export function TimeRangePicker({
  value,
  onChange,
  showRealTime = true,
  realTime = false,
  onRealTimeChange,
  presets = DEFAULT_PRESETS,
  presetLabels,
  minDate,
  maxDate,
  className = "",
  disabled = false,
  size = "md",
}: TimeRangePickerProps) {
  const { t, locale } = useLocale();
  const [isOpen, setIsOpen] = useState(false);
  const [activePreset, setActivePreset] = useState<PresetKey>("24h");
  const [customStart, setCustomStart] = useState<string>("");
  const [customEnd, setCustomEnd] = useState<string>("");
  const dropdownRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);

  // Default preset labels with i18n
  const defaultPresetLabels: Record<PresetKey, string> = useMemo(
    () => ({
      "1h": t("timeRange.last1h"),
      "6h": t("timeRange.last6h"),
      "24h": t("timeRange.last24h"),
      "7d": t("timeRange.last7d"),
      "30d": t("timeRange.last30d"),
      custom: t("timeRange.custom"),
    }),
    [t]
  );

  const getPresetLabel = useCallback(
    (preset: PresetKey) => presetLabels?.[preset] || defaultPresetLabels[preset],
    [presetLabels, defaultPresetLabels]
  );

  // Initialize custom range when value changes
  useEffect(() => {
    if (value) {
      setCustomStart(formatDate(value.start));
      setCustomEnd(formatDate(value.end));
    }
  }, [value]);

  // Close dropdown on outside click
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(e.target as Node) &&
        triggerRef.current &&
        !triggerRef.current.contains(e.target as Node)
      ) {
        setIsOpen(false);
      }
    };

    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  // Handle preset selection
  const handlePresetSelect = useCallback(
    (preset: PresetKey) => {
      setActivePreset(preset);
      if (preset !== "custom") {
        const range = getPresetRange(preset);
        onChange?.(range, preset);
        setIsOpen(false);
      }
    },
    [onChange]
  );

  // Handle custom range apply
  const handleCustomApply = useCallback(() => {
    if (customStart && customEnd) {
      const start = new Date(customStart);
      const end = new Date(customEnd);
      if (start <= end) {
        onChange?.({ start, end }, "custom");
        setIsOpen(false);
      }
    }
  }, [customStart, customEnd, onChange]);

  // Handle real-time toggle
  const handleRealTimeToggle = useCallback(() => {
    onRealTimeChange?.(!realTime);
  }, [realTime, onRealTimeChange]);

  // Display text
  const displayText = useMemo(() => {
    if (realTime) {
      return t("timeRange.realTime");
    }
    if (value) {
      return `${formatDisplayDate(value.start, locale)} - ${formatDisplayDate(value.end, locale)}`;
    }
    return getPresetLabel(activePreset);
  }, [realTime, value, activePreset, getPresetLabel, locale, t]);

  // Size styles
  const sizeStyles = {
    sm: "h-8 text-xs px-2 gap-1.5",
    md: "h-9 text-sm px-3 gap-2",
  };

  return (
    <div className={`relative inline-block ${className}`}>
      {/* Trigger button */}
      <button
        ref={triggerRef}
        onClick={() => !disabled && setIsOpen(!isOpen)}
        disabled={disabled}
        className={`
          flex items-center justify-between rounded-lg
          bg-grid-surface border border-grid-border
          text-grid-text font-mono
          hover:border-cyan-500/50 hover:bg-grid-surface/80
          focus:outline-none focus:ring-2 focus:ring-cyan-500/30
          disabled:opacity-50 disabled:cursor-not-allowed
          transition-all duration-200
          ${sizeStyles[size]}
          ${isOpen ? "border-cyan-500/50 ring-2 ring-cyan-500/20" : ""}
        `}
      >
        <div className="flex items-center gap-2">
          {realTime ? (
            <Zap className="w-4 h-4 text-green-400" />
          ) : (
            <Calendar className="w-4 h-4 text-cyan-400" />
          )}
          <span className="truncate max-w-[200px]">{displayText}</span>
        </div>
        <ChevronDown
          className={`w-4 h-4 text-grid-muted transition-transform ${isOpen ? "rotate-180" : ""}`}
        />
      </button>

      {/* Dropdown */}
      {isOpen && (
        <div
          ref={dropdownRef}
          className="absolute top-full left-0 mt-1 z-50 w-72
                     bg-grid-panel border border-grid-border rounded-xl
                     shadow-2xl shadow-black/30 overflow-hidden
                     animate-[fadeIn_0.15s_ease-out]"
        >
          {/* Real-time toggle */}
          {showRealTime && (
            <div className="p-3 border-b border-grid-border">
              <button
                onClick={handleRealTimeToggle}
                className={`
                  w-full flex items-center justify-between p-2 rounded-lg
                  transition-all duration-200
                  ${realTime
                    ? "bg-green-500/20 border border-green-500/30"
                    : "bg-grid-surface border border-grid-border hover:border-green-500/30"}
                `}
              >
                <div className="flex items-center gap-2">
                  <Zap className={`w-4 h-4 ${realTime ? "text-green-400" : "text-grid-muted"}`} />
                  <span className={`text-sm ${realTime ? "text-green-400" : "text-grid-text"}`}>
                    {t("timeRange.realTimeMode")}
                  </span>
                </div>
                <div
                  className={`
                    w-10 h-5 rounded-full p-0.5 transition-colors
                    ${realTime ? "bg-green-500" : "bg-grid-border"}
                  `}
                >
                  <div
                    className={`
                      w-4 h-4 rounded-full bg-white shadow-sm transition-transform
                      ${realTime ? "translate-x-5" : "translate-x-0"}
                    `}
                  />
                </div>
              </button>
            </div>
          )}

          {/* Presets */}
          <div className="p-2">
            <div className="text-xs font-semibold text-grid-muted uppercase tracking-wider px-2 py-1">
              {t("timeRange.presets")}
            </div>
            <div className="space-y-0.5">
              {presets.map((preset) => (
                <button
                  key={preset}
                  onClick={() => handlePresetSelect(preset)}
                  disabled={realTime}
                  className={`
                    w-full flex items-center justify-between px-3 py-2 rounded-lg
                    text-sm transition-all duration-150
                    disabled:opacity-50 disabled:cursor-not-allowed
                    ${
                      activePreset === preset && !realTime
                        ? "bg-cyan-500/20 text-cyan-400"
                        : "text-grid-text hover:bg-grid-surface"
                    }
                  `}
                >
                  <div className="flex items-center gap-2">
                    <Radio
                      className={`w-4 h-4 ${
                        activePreset === preset && !realTime ? "text-cyan-400" : "text-grid-muted"
                      }`}
                    />
                    <span>{getPresetLabel(preset)}</span>
                  </div>
                  {activePreset === preset && !realTime && (
                    <Check className="w-4 h-4 text-cyan-400" />
                  )}
                </button>
              ))}
            </div>
          </div>

          {/* Custom range */}
          {presets.includes("custom") && activePreset === "custom" && !realTime && (
            <div className="p-3 border-t border-grid-border space-y-3">
              <div className="text-xs font-semibold text-grid-muted uppercase tracking-wider">
                {t("timeRange.customRange")}
              </div>
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <Clock className="w-4 h-4 text-grid-muted flex-shrink-0" />
                  <input
                    type="datetime-local"
                    value={customStart}
                    onChange={(e) => setCustomStart(e.target.value)}
                    min={minDate ? formatDate(minDate) : undefined}
                    max={customEnd || (maxDate ? formatDate(maxDate) : undefined)}
                    className="flex-1 px-2 py-1.5 rounded-md text-xs
                               bg-grid-surface border border-grid-border
                               text-grid-text focus:border-cyan-500/50 focus:outline-none"
                  />
                </div>
                <div className="flex items-center gap-2">
                  <Clock className="w-4 h-4 text-grid-muted flex-shrink-0" />
                  <input
                    type="datetime-local"
                    value={customEnd}
                    onChange={(e) => setCustomEnd(e.target.value)}
                    min={customStart || (minDate ? formatDate(minDate) : undefined)}
                    max={maxDate ? formatDate(maxDate) : undefined}
                    className="flex-1 px-2 py-1.5 rounded-md text-xs
                               bg-grid-surface border border-grid-border
                               text-grid-text focus:border-cyan-500/50 focus:outline-none"
                  />
                </div>
              </div>
              <button
                onClick={handleCustomApply}
                disabled={!customStart || !customEnd}
                className="w-full py-2 rounded-lg text-sm font-medium
                           bg-cyan-500/20 border border-cyan-500/30 text-cyan-400
                           hover:bg-cyan-500/30 disabled:opacity-50 disabled:cursor-not-allowed
                           transition-colors"
              >
                {t("timeRange.apply")}
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default TimeRangePicker;
