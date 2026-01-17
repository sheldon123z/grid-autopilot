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
