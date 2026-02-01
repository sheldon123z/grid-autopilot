/**
 * Service-aware HTTP Client with graceful degradation
 *
 * Wraps the base HttpClient to add:
 * - Service availability checks
 * - Graceful error handling for unimplemented services
 * - Fallback/mock data for development
 */

import { httpClient, ApiError, type RequestConfig as HttpRequestConfig } from '.';
import { isServiceAvailable, ServiceNotAvailableError, SERVICE_STATUS } from '../../config/serviceStatus';

export interface ServiceAwareRequestConfig extends Omit<HttpRequestConfig, 'method'> {
  /**
   * Service key for availability check
   * If provided, the request will fail gracefully if service is not implemented
   */
  serviceKey?: string;

  /**
   * HTTP method (overrides HttpRequestConfig to allow undefined)
   */
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE' | 'PATCH';

  /**
   * Enable fallback mock data for unimplemented services
   */
  enableFallback?: boolean;

  /**
   * Custom fallback data provider
   */
  fallbackData?: any;

  /**
   * Request body
   */
  body?: any;

  /**
   * Query parameters
   */
  params?: Record<string, string | number | boolean | undefined>;
}

/**
 * Check if a service is available and handle gracefully
 */
function checkServiceAvailability(serviceKey?: string): void {
  if (!serviceKey) return;

  if (!isServiceAvailable(serviceKey as keyof typeof SERVICE_STATUS)) {
    const service = SERVICE_STATUS[serviceKey];
    console.warn(
      `[ServiceAwareClient] Service '${serviceKey}' is not implemented.`,
      `Description: ${service.description}`,
      `Note: ${service.note || 'See SERVICE_STATUS for details'}`
    );
  }
}

/**
 * Create a generic mock response for unimplemented services
 */
function createMockResponse(
  serviceKey: string,
  endpoint: string,
  method: string
): any {
  console.log(
    `[ServiceAwareClient] Returning mock data for ${method} ${endpoint} ` +
    `(service: ${serviceKey})`
  );

  // Generic mock response structure
  return {
    data: [],
    total: 0,
    message: `Service '${serviceKey}' is not implemented yet. This is mock data.`,
    serviceNotImplemented: true,
    serviceName: SERVICE_STATUS[serviceKey]?.name,
  };
}

/**
 * Service-aware HTTP client
 *
 * Wraps HttpClient to add service availability checking and graceful degradation
 */
export async function serviceAwareRequest<T = any>(
  endpoint: string,
  config: ServiceAwareRequestConfig = {}
): Promise<T> {
  const {
    serviceKey,
    enableFallback = true,
    fallbackData,
    ...httpClientConfig
  } = config;

  // Check service availability
  checkServiceAvailability(serviceKey);

  // If service is not available and fallback is enabled
  if (serviceKey && !isServiceAvailable(serviceKey as keyof typeof SERVICE_STATUS)) {
    if (enableFallback) {
      if (fallbackData !== undefined) {
        return fallbackData as T;
      }
      return createMockResponse(
        serviceKey,
        endpoint,
        httpClientConfig.method || 'GET'
      ) as T;
    }
    throw new ServiceNotAvailableError(serviceKey);
  }

  // Proceed with normal HTTP request
  try {
    const requestMethod = httpClientConfig.method || 'GET';
    
    // Build HttpClient config
    const configForClient: any = {
      ...httpClientConfig,
      method: requestMethod,
    };
    
    // Filter undefined from params before passing to httpClient
    if (httpClientConfig.params) {
      const filteredParams = Object.fromEntries(
        Object.entries(httpClientConfig.params).filter(([_, value]) => value !== undefined)
      );
      // Only include params if not empty
      if (Object.keys(filteredParams).length > 0) {
        configForClient.params = filteredParams as Record<string, string | number | boolean>;
      }
    }
    
    // Use appropriate HttpClient method based on request method
    switch (requestMethod) {
      case 'GET':
        return await httpClient.get<T>(endpoint, configForClient);
      case 'POST':
        return await httpClient.post<T>(endpoint, configForClient.body || {}, configForClient);
      case 'PUT':
        return await httpClient.put<T>(endpoint, configForClient.body || {}, configForClient);
      case 'DELETE':
        return await httpClient.delete<T>(endpoint, configForClient);
      case 'PATCH':
        return await httpClient.patch<T>(endpoint, configForClient.body || {}, configForClient);
      default:
        return await httpClient.get<T>(endpoint, configForClient);
    }
  } catch (error) {
    // Handle API errors
    if (error instanceof ApiError) {
      // Re-throw as is for client to handle
      throw error;
    }
    // Handle other errors
    throw error;
  }
}

/**
 * Convenience methods for common HTTP operations
 */
export const serviceAwareClient = {
  request: serviceAwareRequest,
  get: <T = any>(endpoint: string, config?: ServiceAwareRequestConfig) =>
    serviceAwareRequest<T>(endpoint, { ...config, method: 'GET' }),

  post: <T = any>(endpoint: string, data?: any, config?: ServiceAwareRequestConfig) =>
    serviceAwareRequest<T>(endpoint, { ...config, method: 'POST', body: data }),

  put: <T = any>(endpoint: string, data?: any, config?: ServiceAwareRequestConfig) =>
    serviceAwareRequest<T>(endpoint, { ...config, method: 'PUT', body: data }),

  delete: <T = any>(endpoint: string, config?: ServiceAwareRequestConfig) =>
    serviceAwareRequest<T>(endpoint, { ...config, method: 'DELETE' }),

  patch: <T = any>(endpoint: string, data?: any, config?: ServiceAwareRequestConfig) =>
    serviceAwareRequest<T>(endpoint, { ...config, method: 'PATCH', body: data }),
};

/**
 * Export for backward compatibility
 */
export { ServiceNotAvailableError, isServiceAvailable, SERVICE_STATUS };
