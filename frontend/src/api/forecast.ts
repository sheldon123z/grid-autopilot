/**
 * 时序预测 API 客户端
 *
 * @module api/forecast
 */

import { apiClient } from "./client";
import type {
  ForecastRequest,
  ForecastResponse,
  ForecastModelInfo,
  AutoSelectRequest,
  AutoSelectResponse,
  BenchmarkRequest,
  BenchmarkResponse,
  ModelCategory,
} from "../types/forecast";

const BASE_URL = "/gmcp/time-series/api/v1";

/**
 * 预测 API
 */
export const forecastApi = {
  /**
   * 执行时序预测
   *
   * @param request - 预测请求
   * @returns 预测响应
   *
   * @example
   * ```ts
   * const response = await forecastApi.forecast({
   *   data: [1, 2, 3, 4, 5, ...],
   *   model_id: "auto",
   *   horizon: 96,
   * });
   * ```
   */
  async forecast(request: ForecastRequest): Promise<ForecastResponse> {
    const response = await apiClient.post<ForecastResponse>(
      `${BASE_URL}/forecast`,
      request
    );
    return response.data;
  },

  /**
   * 列出所有可用模型
   *
   * @param filters - 筛选条件
   * @returns 模型列表
   */
  async listModels(filters?: {
    category?: ModelCategory;
    supports_multivariate?: boolean;
    supports_probabilistic?: boolean;
  }): Promise<{ models: ForecastModelInfo[]; total: number }> {
    const params = new URLSearchParams();
    if (filters?.category) params.append("category", filters.category);
    if (filters?.supports_multivariate !== undefined) {
      params.append("supports_multivariate", String(filters.supports_multivariate));
    }
    if (filters?.supports_probabilistic !== undefined) {
      params.append("supports_probabilistic", String(filters.supports_probabilistic));
    }

    const response = await apiClient.get<{ models: ForecastModelInfo[]; total: number }>(
      `${BASE_URL}/models?${params.toString()}`
    );
    return response.data;
  },

  /**
   * 自动选择最佳模型
   *
   * @param request - 自动选择请求
   * @returns 模型推荐结果
   */
  async autoSelect(request: AutoSelectRequest): Promise<AutoSelectResponse> {
    const response = await apiClient.post<AutoSelectResponse>(
      `${BASE_URL}/autoselect`,
      request
    );
    return response.data;
  },

  /**
   * 对模型进行基准测试
   *
   * @param modelId - 模型ID
   * @param request - 基准测试请求
   * @returns 基准测试结果
   */
  async benchmark(
    modelId: string,
    request: BenchmarkRequest
  ): Promise<BenchmarkResponse> {
    const response = await apiClient.post<BenchmarkResponse>(
      `${BASE_URL}/models/${modelId}/benchmark`,
      request
    );
    return response.data;
  },

  /**
   * 获取模型信息
   *
   * @param modelId - 模型ID
   * @returns 模型信息
   */
  async getModelInfo(modelId: string): Promise<ForecastModelInfo | null> {
    const { models } = await this.listModels();
    return models.find((m) => m.id === modelId) || null;
  },
};

/**
 * 预测 Hook 返回类型
 */
export interface UseForecastResult {
  /** 执行预测 */
  forecast: (request: ForecastRequest) => Promise<ForecastResponse>;
  /** 预测中 */
  isForecasting: boolean;
  /** 预测结果 */
  forecastData: ForecastResponse | null;
  /** 错误信息 */
  error: Error | null;
  /** 清除结果 */
  clearForecast: () => void;
}

/**
 * 模型列表 Hook 返回类型
 */
export interface UseModelsResult {
  /** 模型列表 */
  models: ForecastModelInfo[];
  /** 加载中 */
  isLoading: boolean;
  /** 错误信息 */
  error: Error | null;
  /** 刷新列表 */
  refresh: () => Promise<void>;
}
