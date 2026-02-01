/**
 * Environment Variable Validation
 *
 * Validates required environment variables at application startup.
 * Provides type-safe access to environment variables with fallback values.
 */

// ============================================
// Types
// ============================================

export interface EnvironmentConfig {
  /** API base URL */
  apiBaseUrl: string;

  /** Application environment (development, production, test) */
  environment: 'development' | 'production' | 'test';

  /** Whether to enable debug logging */
  debugMode: boolean;

  /** Application version */
  version: string;

  /** Whether source maps are enabled */
  sourceMapsEnabled: boolean;
}

export interface EnvironmentValidationResult {
  /** Whether validation passed */
  valid: boolean;

  /** List of validation errors */
  errors: string[];

  /** List of validation warnings */
  warnings: string[];

  /** Validated configuration */
  config: EnvironmentConfig;
}

// ============================================
// Environment Variable Schema
// ============================================

interface EnvVarSchema {
  /** Variable name */
  name: string;

  /** Whether the variable is required */
  required: boolean;

  /** Default value if not provided */
  defaultValue?: string;

  /** Validation function */
  validate?: (value: string) => boolean;

  /** Error message for validation failure */
  validationError?: string;

  /** Description of the variable */
  description: string;
}

const ENV_SCHEMA: EnvVarSchema[] = [
  {
    name: 'VITE_API_BASE_URL',
    required: false,
    defaultValue: '/api',
    validate: (value) => value.startsWith('/') || value.startsWith('http'),
    validationError: 'API_BASE_URL must start with / or http',
    description: 'Base URL for API requests',
  },
  {
    name: 'MODE',
    required: false,
    defaultValue: 'development',
    validate: (value) => ['development', 'production', 'test'].includes(value),
    validationError: 'MODE must be one of: development, production, test',
    description: 'Application environment mode',
  },
  {
    name: 'VITE_DEBUG',
    required: false,
    defaultValue: 'false',
    validate: (value) => ['true', 'false'].includes(value.toLowerCase()),
    validationError: 'VITE_DEBUG must be true or false',
    description: 'Enable debug logging',
  },
  {
    name: 'VITE_VERSION',
    required: false,
    defaultValue: '0.0.0',
    description: 'Application version',
  },
];

// ============================================
// Validation Functions
// ============================================

/**
 * Get environment variable value
 */
function getEnvVar(name: string, defaultValue?: string): string | undefined {
  // Vite exposes env vars through import.meta.env
  const value = import.meta.env[name];
  return value !== undefined && value !== '' ? String(value) : defaultValue;
}

/**
 * Validate a single environment variable
 */
function validateEnvVar(schema: EnvVarSchema): {
  valid: boolean;
  error?: string;
  warning?: string;
  value: string | undefined;
} {
  const value = getEnvVar(schema.name, schema.defaultValue);

  // Check if required
  if (schema.required && !value) {
    return {
      valid: false,
      error: `Required environment variable ${schema.name} is not defined. ${schema.description}`,
      value,
    };
  }

  // Use default if not provided
  if (!value && schema.defaultValue) {
    return {
      valid: true,
      warning: `Environment variable ${schema.name} not provided, using default: ${schema.defaultValue}`,
      value: schema.defaultValue,
    };
  }

  // Validate value
  if (value && schema.validate && !schema.validate(value)) {
    return {
      valid: false,
      error: schema.validationError || `Invalid value for ${schema.name}: ${value}`,
      value,
    };
  }

  return { valid: true, value };
}

/**
 * Validate all environment variables
 */
export function validateEnvironment(): EnvironmentValidationResult {
  const errors: string[] = [];
  const warnings: string[] = [];
  const values: Record<string, string | undefined> = {};

  // Validate each variable
  for (const schema of ENV_SCHEMA) {
    const result = validateEnvVar(schema);

    if (result.error) {
      errors.push(result.error);
    }

    if (result.warning) {
      warnings.push(result.warning);
    }

    values[schema.name] = result.value;
  }

  // Build configuration
  const config: EnvironmentConfig = {
    apiBaseUrl: values.VITE_API_BASE_URL || '/api',
    environment: (values.MODE as EnvironmentConfig['environment']) || 'development',
    debugMode: values.VITE_DEBUG?.toLowerCase() === 'true',
    version: values.VITE_VERSION || '0.0.0',
    sourceMapsEnabled: import.meta.env.DEV,
  };

  return {
    valid: errors.length === 0,
    errors,
    warnings,
    config,
  };
}

/**
 * Validate environment and throw if invalid
 */
export function validateEnvironmentOrThrow(): EnvironmentConfig {
  const result = validateEnvironment();

  // Log warnings
  if (result.warnings.length > 0) {
    console.warn('Environment configuration warnings:');
    result.warnings.forEach((warning) => console.warn(`  - ${warning}`));
  }

  // Throw on errors
  if (!result.valid) {
    const errorMessage = [
      'Environment configuration errors:',
      ...result.errors.map((error) => `  - ${error}`),
      '',
      'Please check your .env file or environment variables.',
    ].join('\n');

    throw new Error(errorMessage);
  }

  return result.config;
}

/**
 * Get validated environment configuration
 * Returns configuration with default values, logs warnings
 */
export function getEnvironmentConfig(): EnvironmentConfig {
  const result = validateEnvironment();

  // Log warnings in development
  if (import.meta.env.DEV && result.warnings.length > 0) {
    console.warn('Environment configuration warnings:');
    result.warnings.forEach((warning) => console.warn(`  - ${warning}`));
  }

  // Log errors in development (but don't throw)
  if (import.meta.env.DEV && result.errors.length > 0) {
    console.error('Environment configuration errors:');
    result.errors.forEach((error) => console.error(`  - ${error}`));
  }

  return result.config;
}

// ============================================
// Environment Configuration Singleton
// ============================================

/**
 * Validated environment configuration
 * Available after calling validateEnvironment()
 */
export const env: EnvironmentConfig = getEnvironmentConfig();

// ============================================
// Utility Functions
// ============================================

/**
 * Check if running in development mode
 */
export function isDevelopment(): boolean {
  return env.environment === 'development';
}

/**
 * Check if running in production mode
 */
export function isProduction(): boolean {
  return env.environment === 'production';
}

/**
 * Check if running in test mode
 */
export function isTest(): boolean {
  return env.environment === 'test';
}

/**
 * Check if debug mode is enabled
 */
export function isDebugMode(): boolean {
  return env.debugMode;
}

/**
 * Log debug message (only in debug mode)
 */
export function debugLog(...args: unknown[]): void {
  if (isDebugMode()) {
    console.log('[DEBUG]', ...args);
  }
}

// ============================================
// Exports
// ============================================

export default {
  env,
  validateEnvironment,
  validateEnvironmentOrThrow,
  getEnvironmentConfig,
  isDevelopment,
  isProduction,
  isTest,
  isDebugMode,
  debugLog,
};
