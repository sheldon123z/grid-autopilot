/**
 * Internationalization (i18n) Module
 *
 * This module provides a simple i18n system for the application.
 * It supports Chinese (zh-CN) and English (en-US) locales.
 */

import { zhCN, type Locale } from './zh-CN';
import { enUS } from './en-US';

export type LocaleKey = 'zh-CN' | 'en-US';

export const locales: Record<LocaleKey, Locale> = {
  'zh-CN': zhCN,
  'en-US': enUS,
};

export const localeNames: Record<LocaleKey, string> = {
  'zh-CN': '简体中文',
  'en-US': 'English',
};

// Default locale
const DEFAULT_LOCALE: LocaleKey = 'zh-CN';

// Storage key
const LOCALE_STORAGE_KEY = 'app-locale';

/**
 * Get the current locale from localStorage or browser settings
 */
export function getCurrentLocale(): LocaleKey {
  // Try localStorage first
  const stored = localStorage.getItem(LOCALE_STORAGE_KEY);
  if (stored && isValidLocale(stored)) {
    return stored as LocaleKey;
  }

  // Try browser language
  const browserLang = navigator.language;
  if (browserLang.startsWith('zh')) {
    return 'zh-CN';
  }
  if (browserLang.startsWith('en')) {
    return 'en-US';
  }

  return DEFAULT_LOCALE;
}

/**
 * Set the current locale
 */
export function setCurrentLocale(locale: LocaleKey): void {
  if (isValidLocale(locale)) {
    localStorage.setItem(LOCALE_STORAGE_KEY, locale);
  }
}

/**
 * Check if a locale is valid
 */
export function isValidLocale(locale: string): locale is LocaleKey {
  return locale in locales;
}

/**
 * Get translations for the current locale
 */
export function getTranslations(locale?: LocaleKey): Locale {
  const currentLocale = locale || getCurrentLocale();
  return locales[currentLocale] || locales[DEFAULT_LOCALE];
}

/**
 * Get a nested translation value by key path
 *
 * @example
 * t('common.loading') // returns '加载中...'
 * t('aiAssistant.title') // returns 'AI智能助手'
 */
export function t(keyPath: string, locale?: LocaleKey): string {
  const translations = getTranslations(locale);
  const keys = keyPath.split('.');

  let value: unknown = translations;
  for (const key of keys) {
    if (value && typeof value === 'object' && key in value) {
      value = (value as Record<string, unknown>)[key];
    } else {
      // Return the key path if translation not found
      return keyPath;
    }
  }

  return typeof value === 'string' ? value : keyPath;
}

/**
 * Format a translation with variables
 *
 * @example
 * format('{n} minutes ago', { n: 5 }) // returns '5 minutes ago'
 */
export function format(template: string, vars: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (_, key) => {
    return key in vars ? String(vars[key]) : `{${key}}`;
  });
}

/**
 * Create a scoped translator for a specific namespace
 *
 * @example
 * const ta = createScopedTranslator('aiAssistant');
 * ta('title') // returns 'AI智能助手'
 */
export function createScopedTranslator(namespace: string, locale?: LocaleKey) {
  return (key: string) => t(`${namespace}.${key}`, locale);
}

// Re-export types
export type { Locale };
export { zhCN, enUS };
