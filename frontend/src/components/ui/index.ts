// Shared UI Components
export { PageHeader } from "./PageHeader";
export { StatCard, StatGrid } from "./StatCard";
export { FilterBar, FilterChip, FilterChipGroup } from "./FilterBar";
export { EmptyState, InlineEmpty } from "./EmptyState";
export {
  Skeleton,
  SkeletonText,
  SkeletonCard,
  SkeletonTable,
  SkeletonChart,
  LoadingPage,
  Spinner,
} from "./LoadingState";

// Chart & Data Components
export { EChartsWrapper, GRID_THEME } from "./EChartsWrapper";
export type { ColumnDef, SortState, SortDirection, DataTableProps } from "./DataTable";
export { DataTable } from "./DataTable";
export type { TimeRange, PresetKey, TimeRangePickerProps } from "./TimeRangePicker";
export { TimeRangePicker } from "./TimeRangePicker";
export type { ExportFormat, ExportOption, ExportButtonProps } from "./ExportButton";
export { ExportButton, exportToJSON, exportToCSV, exportToExcel, downloadFile } from "./ExportButton";

// 用户体验增强组件
// 聊天骨架屏组件
export {
  ChatMessageSkeleton,
  ChatListSkeleton,
  TypingIndicator,
  StreamingMessageSkeleton,
  ChatWindowSkeleton,
} from "./ChatSkeleton";

// 进度指示器组件
export {
  ProgressIndicator,
  LinearProgress,
  CircularProgress,
  StepProgress,
  SmartLoadingIndicator,
  type ProgressIndicatorProps,
  type LinearProgressProps,
  type CircularProgressProps,
  type StepProgressProps,
  type ProgressStatus,
} from "./ProgressIndicator";

// 错误处理组件
export {
  ErrorDisplay,
  InlineError,
  ErrorToast,
  ErrorBoundaryFallback,
  SuccessMessage,
  ErrorType,
  createErrorFromResponse,
  createErrorFromException,
  type ErrorInfo,
} from "./ErrorHandler";

// 确认对话框组件
export {
  ConfirmDialog,
  useConfirm,
  confirmDelete,
  CancellableAction,
  ProgressDialog,
  type ConfirmDialogType,
} from "./ConfirmDialog";

// 状态反馈组件
export {
  StatusFeedback,
  Toast,
  useToast,
  InlineStatus,
  StatusList,
  ActionButton,
  type FeedbackStatus,
} from "./StatusFeedback";

// 图片懒加载组件
export {
  LazyImage,
  LazyBackground,
  LazyGallery,
  ResponsiveImage,
  type LazyImageProps,
  type LazyBackgroundProps,
  type LazyGalleryProps,
  type ResponsiveImageProps,
} from "./LazyImage";

// 资源预加载组件
export {
  PreloadLink,
  PrefetchLink,
  PreconnectLink,
  CriticalResources,
  RoutePreloader,
  Preload3DResources,
  GridAutoPilotCriticalResources,
  preloadOnIdle,
  type PreloadLinkProps,
  type PrefetchLinkProps,
  type PreconnectLinkProps,
  type CriticalResourcesProps,
  type RoutePreloaderProps,
  type PreloadAs,
} from "./Preload";

// ============================================
// 移动端响应式组件
// ============================================

// 响应式容器组件
export {
  MobilePageContainer,
  ResponsiveGrid,
  ResponsiveCard,
  ResponsiveStatCard,
  ResponsiveSection,
  ResponsiveEmptyState,
} from "./ResponsiveContainer";

// 响应式表格组件
export {
  ResponsiveTable,
  MobileList,
  type TableColumn,
} from "./ResponsiveTable";

// 响应式图表组件
export {
  ResponsiveChartContainer,
  ResponsiveLegend,
  MobileChartPlaceholder,
  useChartMargins,
  useChartFontSizes,
  useAxisProps,
  useChartTooltipStyle,
  type ChartMargins,
  type ChartFontSizes,
} from "./ResponsiveChart";

// 移动端控件组件
export {
  TouchButton,
  TouchInput,
  TouchSelect,
  TouchChip,
  TouchToggle,
  ActionSheetItem,
} from "./MobileControls";

// 移动端弹出框组件
export {
  MobileSheet,
  MobileConfirmSheet,
  MobileActionSheet,
} from "./MobileSheet";

// 响应式调试组件
export { ResponsiveDebug } from "./ResponsiveDebug";

// ============================================
// 状态徽章组件
// ============================================
export {
  RiskLevelBadge,
  SeverityBadge,
  TicketStatusBadge,
  ValidationStatusBadge,
  DiscrepancyStatusBadge,
  DiscrepancyTypeBadge,
  getRiskColor,
  getRiskLevelLabel,
  riskLevelConfig,
  severityConfig,
  ticketStatusConfig,
  validationStatusConfig,
  type RiskLevel,
  type SeverityLevel,
  type ValidationStatus,
  type TicketStatus,
  type DiscrepancyStatus,
  type DiscrepancyType,
} from "./StatusBadges";

// ============================================
// 动画指标组件
// ============================================
export {
  useAnimatedCounter,
  AnimatedNumber,
  LoadingBar,
  AnimatedProgressBar,
  RiskGauge,
  MetricCard,
  containerVariants,
  cardVariants,
  pulseVariants,
  itemVariants,
} from "./AnimatedMetrics";

// ============================================
// HUD Sci-Fi 组件
// ============================================
export {
  HUDPanel,
  ToggleSwitch,
  ControlButton,
  MeasurementRow,
  AnimatedNumber as HUDAnimatedNumber,
  HUDStatCard,
  HUDDivider,
  SectionLabel,
  ModeButtonGroup,
  HUDDropdown,
  THEME_COLORS,
  panelVariants,
  slideInLeft,
  slideInRight,
  fadeInScale,
  type ThemeVariant,
} from "./HUDComponents";

// ============================================
// 通用按钮组件
// ============================================
export { GlowButton } from "./GlowButton";
export { IconButton } from "./IconButton";

// ============================================
// 搜索和分页组件
// ============================================
export { SearchInput } from "./SearchInput";
export { Pagination } from "./Pagination";
export { ConfidenceBar } from "./ConfidenceBar";
