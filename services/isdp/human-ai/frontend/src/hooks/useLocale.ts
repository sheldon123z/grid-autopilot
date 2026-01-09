/**
 * React Hook for Internationalization
 *
 * This hook provides easy access to translations and locale management.
 */

import { useState, useCallback, useEffect, useMemo } from 'react';
import {
  getCurrentLocale,
  setCurrentLocale,
  getTranslations,
  t,
  format,
  createScopedTranslator,
  localeNames,
  type LocaleKey,
  type Locale,
} from '../locales';

interface UseLocaleReturn {
  /** Current locale code */
  locale: LocaleKey;
  /** Human-readable locale name */
  localeName: string;
  /** All translations for current locale */
  translations: Locale;
  /** Translation function */
  t: (keyPath: string) => string;
  /** Format function for templates with variables */
  format: (template: string, vars: Record<string, string | number>) => string;
  /** Create a scoped translator for a namespace */
  scoped: (namespace: string) => (key: string) => string;
  /** Change the current locale */
  setLocale: (locale: LocaleKey) => void;
  /** Available locales */
  availableLocales: { key: LocaleKey; name: string }[];
}

/**
 * Hook to use internationalization in components
 *
 * @example
 * function MyComponent() {
 *   const { t, locale, setLocale } = useLocale();
 *
 *   return (
 *     <div>
 *       <h1>{t('aiAssistant.title')}</h1>
 *       <button onClick={() => setLocale('en-US')}>English</button>
 *     </div>
 *   );
 * }
 */
export function useLocale(): UseLocaleReturn {
  const [locale, setLocaleState] = useState<LocaleKey>(getCurrentLocale);

  // Update state when locale changes in localStorage (e.g., from another tab)
  useEffect(() => {
    const handleStorageChange = (e: StorageEvent) => {
      if (e.key === 'app-locale' && e.newValue) {
        setLocaleState(e.newValue as LocaleKey);
      }
    };

    window.addEventListener('storage', handleStorageChange);
    return () => window.removeEventListener('storage', handleStorageChange);
  }, []);

  const setLocale = useCallback((newLocale: LocaleKey) => {
    setCurrentLocale(newLocale);
    setLocaleState(newLocale);
    // Optionally trigger a page reload or update document language
    document.documentElement.lang = newLocale;
  }, []);

  const translations = useMemo(() => getTranslations(locale), [locale]);

  const translate = useCallback(
    (keyPath: string) => t(keyPath, locale),
    [locale]
  );

  const formatFn = useCallback(
    (template: string, vars: Record<string, string | number>) => format(template, vars),
    []
  );

  const scoped = useCallback(
    (namespace: string) => createScopedTranslator(namespace, locale),
    [locale]
  );

  const availableLocales = useMemo(
    () =>
      Object.entries(localeNames).map(([key, name]) => ({
        key: key as LocaleKey,
        name,
      })),
    []
  );

  return {
    locale,
    localeName: localeNames[locale],
    translations,
    t: translate,
    format: formatFn,
    scoped,
    setLocale,
    availableLocales,
  };
}

/**
 * Create a hook for a specific namespace
 *
 * @example
 * const useAIAssistantLocale = createScopedLocaleHook('aiAssistant');
 *
 * function AIComponent() {
 *   const { t } = useAIAssistantLocale();
 *   return <h1>{t('title')}</h1>; // same as t('aiAssistant.title')
 * }
 */
export function createScopedLocaleHook(namespace: string) {
  return function useScopedLocale() {
    const localeHook = useLocale();
    const scopedT = useMemo(
      () => createScopedTranslator(namespace, localeHook.locale),
      [localeHook.locale]
    );

    return {
      ...localeHook,
      t: scopedT,
    };
  };
}

export default useLocale;
