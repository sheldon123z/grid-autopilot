/**
 * Date Utility Functions
 *
 * 日期处理工具函数
 */

/**
 * 格式化相对时间（如"3分钟前"、"2小时前"）
 */
export function formatDistanceToNow(date: Date, locale = "zh"): string {
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffSeconds = Math.floor(diffMs / 1000);
  const diffMinutes = Math.floor(diffSeconds / 60);
  const diffHours = Math.floor(diffMinutes / 60);
  const diffDays = Math.floor(diffHours / 24);
  const diffWeeks = Math.floor(diffDays / 7);
  const diffMonths = Math.floor(diffDays / 30);

  const isZh = locale.startsWith("zh");

  if (diffSeconds < 60) {
    return isZh ? "刚刚" : "just now";
  }

  if (diffMinutes < 60) {
    return isZh
      ? `${diffMinutes}分钟前`
      : `${diffMinutes} minute${diffMinutes > 1 ? "s" : ""} ago`;
  }

  if (diffHours < 24) {
    return isZh
      ? `${diffHours}小时前`
      : `${diffHours} hour${diffHours > 1 ? "s" : ""} ago`;
  }

  if (diffDays < 7) {
    return isZh
      ? `${diffDays}天前`
      : `${diffDays} day${diffDays > 1 ? "s" : ""} ago`;
  }

  if (diffWeeks < 4) {
    return isZh
      ? `${diffWeeks}周前`
      : `${diffWeeks} week${diffWeeks > 1 ? "s" : ""} ago`;
  }

  if (diffMonths < 12) {
    return isZh
      ? `${diffMonths}个月前`
      : `${diffMonths} month${diffMonths > 1 ? "s" : ""} ago`;
  }

  const years = Math.floor(diffDays / 365);
  return isZh
    ? `${years}年前`
    : `${years} year${years > 1 ? "s" : ""} ago`;
}

/**
 * 格式化日期为本地字符串
 */
export function formatDate(
  date: Date | string | number,
  options: Intl.DateTimeFormatOptions = {}
): string {
  const d = new Date(date);
  const defaultOptions: Intl.DateTimeFormatOptions = {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    ...options,
  };
  return d.toLocaleDateString("zh-CN", defaultOptions);
}

/**
 * 格式化日期时间
 */
export function formatDateTime(
  date: Date | string | number,
  options: Intl.DateTimeFormatOptions = {}
): string {
  const d = new Date(date);
  const defaultOptions: Intl.DateTimeFormatOptions = {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    ...options,
  };
  return d.toLocaleString("zh-CN", defaultOptions);
}

/**
 * 格式化时间
 */
export function formatTime(
  date: Date | string | number,
  showSeconds = false
): string {
  const d = new Date(date);
  const options: Intl.DateTimeFormatOptions = {
    hour: "2-digit",
    minute: "2-digit",
    ...(showSeconds && { second: "2-digit" }),
  };
  return d.toLocaleTimeString("zh-CN", options);
}

/**
 * 判断是否为今天
 */
export function isToday(date: Date | string | number): boolean {
  const d = new Date(date);
  const today = new Date();
  return (
    d.getFullYear() === today.getFullYear() &&
    d.getMonth() === today.getMonth() &&
    d.getDate() === today.getDate()
  );
}

/**
 * 判断是否为昨天
 */
export function isYesterday(date: Date | string | number): boolean {
  const d = new Date(date);
  const yesterday = new Date();
  yesterday.setDate(yesterday.getDate() - 1);
  return (
    d.getFullYear() === yesterday.getFullYear() &&
    d.getMonth() === yesterday.getMonth() &&
    d.getDate() === yesterday.getDate()
  );
}

/**
 * 获取友好的日期显示（今天/昨天/具体日期）
 */
export function getFriendlyDate(
  date: Date | string | number,
  locale = "zh"
): string {
  const isZh = locale.startsWith("zh");

  if (isToday(date)) {
    return isZh ? "今天" : "Today";
  }

  if (isYesterday(date)) {
    return isZh ? "昨天" : "Yesterday";
  }

  return formatDate(date);
}

/**
 * 智能格式化日期显示
 * - 今天：显示时间
 * - 昨天：显示"昨天 HH:mm"
 * - 今年：显示"MM-DD HH:mm"
 * - 往年：显示"YYYY-MM-DD"
 */
export function smartFormatDate(
  date: Date | string | number,
  locale = "zh"
): string {
  const d = new Date(date);
  const now = new Date();
  const isZh = locale.startsWith("zh");

  if (isToday(d)) {
    return formatTime(d);
  }

  if (isYesterday(d)) {
    const time = formatTime(d);
    return isZh ? `昨天 ${time}` : `Yesterday ${time}`;
  }

  if (d.getFullYear() === now.getFullYear()) {
    return d.toLocaleDateString(isZh ? "zh-CN" : "en-US", {
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  return formatDate(d);
}
