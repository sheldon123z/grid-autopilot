import { useCallback, useMemo } from "react";
import { useAppStore } from "../stores/appStore";
import { t as translate, format, type LocaleKey } from "../locales";

/**
 * React hook for internationalization
 *
 * @example
 * // Basic usage
 * const { t, locale } = useTranslation();
 * return <h1>{t('common.title')}</h1>;
 *
 * @example
 * // With namespace
 * const { t } = useTranslation('timeSeries');
 * return <span>{t('anomalyCount')}</span>; // translates 'timeSeries.anomalyCount'
 *
 * @example
 * // With variables
 * const { t, f } = useTranslation();
 * return <span>{f(t('common.itemCount'), { count: 5 })}</span>;
 */
export function useTranslation(namespace?: string) {
  const locale = useAppStore((state) => state.locale);
  const setLocale = useAppStore((state) => state.setLocale);

  // Translation function - optionally scoped to namespace
  const t = useCallback(
    (key: string, vars?: Record<string, string | number>): string => {
      const fullKey = namespace ? `${namespace}.${key}` : key;
      const translated = translate(fullKey, locale);
      return vars ? format(translated, vars) : translated;
    },
    [namespace, locale]
  );

  // Format function for variable substitution
  const f = useCallback(
    (template: string, vars: Record<string, string | number>): string => {
      return format(template, vars);
    },
    []
  );

  // Check if current locale is Chinese
  const isZh = useMemo(() => locale === "zh-CN", [locale]);

  // Toggle between zh-CN and en-US
  const toggleLocale = useCallback(() => {
    setLocale(locale === "zh-CN" ? "en-US" : "zh-CN");
  }, [locale, setLocale]);

  return {
    t,
    f,
    locale,
    isZh,
    setLocale,
    toggleLocale,
  };
}

/**
 * Helper to create bilingual text inline without translation files
 * Useful for quick prototyping or dynamic content
 *
 * @example
 * const { bi } = useBilingual();
 * return <h1>{bi('Hello', '你好')}</h1>;
 */
export function useBilingual() {
  const locale = useAppStore((state) => state.locale);
  const isZh = locale === "zh-CN";

  const bi = useCallback(
    (en: string, zh: string): string => {
      return isZh ? zh : en;
    },
    [isZh]
  );

  return { bi, isZh, locale };
}

export default useTranslation;
