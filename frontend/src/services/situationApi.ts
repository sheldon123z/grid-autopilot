/**
 * Situation Awareness API Client
 *
 * Provides API methods to interact with the FCDS Situation Awareness Service
 * for grid situation evaluation and risk prediction.
 */

import type {
  EvaluateRequest,
  EvaluateResponse,
  GridSituation,
  HealthResponse,
  PredictRequest,
  PredictResponse,
  StatusResponse,
  TimeHorizon,
} from "../types/decision";

const API_BASE = "/api/v1/situation";

/**
 * Custom error class for API errors
 */
export class SituationApiError extends Error {
  constructor(
    message: string,
    public statusCode?: number,
    public details?: unknown
  ) {
    super(message);
    this.name = "SituationApiError";
  }
}

/**
 * Handle API response and extract data or throw error
 */
async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let errorMessage = `API request failed with status ${response.status}`;
    let details: unknown = undefined;

    try {
      const errorData = await response.json();
      if (errorData.detail) {
        errorMessage = errorData.detail;
        details = errorData;
      }
    } catch {
      // Ignore JSON parsing errors
    }

    throw new SituationApiError(errorMessage, response.status, details);
  }

  return response.json() as Promise<T>;
}

/**
 * Situation Awareness API methods
 */
export const situationApi = {
  /**
   * Health check endpoint
   *
   * Returns service status and configuration information.
   */
  healthCheck: async (): Promise<HealthResponse> => {
    const response = await fetch(`${API_BASE}/health`);
    return handleResponse<HealthResponse>(response);
  },

  /**
   * Get current grid situation status
   *
   * Returns a simplified status view suitable for dashboards and monitoring.
   * Note: This endpoint returns mock status in development.
   */
  getStatus: async (): Promise<StatusResponse> => {
    const response = await fetch(`${API_BASE}/status`);
    return handleResponse<StatusResponse>(response);
  },

  /**
   * Evaluate current grid situation
   *
   * Analyzes the current grid state and provides a comprehensive risk assessment
   * including situation level, factor scores, and actionable recommendations.
   *
   * @param situation - Current grid situation snapshot
   * @param includePredictions - Whether to include future risk predictions
   */
  evaluate: async (
    situation: GridSituation,
    includePredictions = false
  ): Promise<EvaluateResponse> => {
    const request: EvaluateRequest = {
      situation,
      include_predictions: includePredictions,
    };

    const response = await fetch(`${API_BASE}/evaluate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
    });

    return handleResponse<EvaluateResponse>(response);
  },

  /**
   * Predict future grid risk
   *
   * Uses spatio-temporal analysis to forecast grid risk at specified time horizons.
   *
   * @param situation - Current grid situation snapshot
   * @param timeHorizon - Prediction time horizon
   * @param allHorizons - Whether to predict for all time horizons
   */
  predict: async (
    situation: GridSituation,
    timeHorizon: TimeHorizon = "short_term",
    allHorizons = false
  ): Promise<PredictResponse> => {
    const request: PredictRequest = {
      situation,
      time_horizon: timeHorizon,
      all_horizons: allHorizons,
    };

    const response = await fetch(`${API_BASE}/predict`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
    });

    return handleResponse<PredictResponse>(response);
  },

  /**
   * Evaluate with full predictions for all time horizons
   *
   * Convenience method that calls evaluate with include_predictions=true
   *
   * @param situation - Current grid situation snapshot
   */
  evaluateWithPredictions: async (
    situation: GridSituation
  ): Promise<EvaluateResponse> => {
    return situationApi.evaluate(situation, true);
  },
};

// ============================================
// Mock Data Generators (for development/testing)
// ============================================

/**
 * Generate a sample grid situation for testing
 */
export function createMockGridSituation(): GridSituation {
  const now = new Date().toISOString();

  return {
    timestamp: now,
    topology_state: {
      node_states: {
        "BUS-001": 1,
        "BUS-002": 1,
        "BUS-003": 1,
        "TRANS-001": 1,
        "TRANS-002": 1,
        "BREAKER-001": 1,
        "BREAKER-002": 1,
        "LINE-001": 1,
        "LINE-002": 1,
      },
      edge_states: {
        "BUS-001-TRANS-001": 1,
        "TRANS-001-BUS-002": 1,
        "BUS-002-BREAKER-001": 1,
        "BREAKER-001-LINE-001": 1,
        "LINE-001-BUS-003": 1,
      },
      device_types: {
        "BUS-001": "bus",
        "BUS-002": "bus",
        "BUS-003": "bus",
        "TRANS-001": "transformer",
        "TRANS-002": "transformer",
        "BREAKER-001": "breaker",
        "BREAKER-002": "breaker",
        "LINE-001": "line",
        "LINE-002": "line",
      },
    },
    measurement_state: {
      voltages: {
        "BUS-001": 1.02,
        "BUS-002": 1.01,
        "BUS-003": 0.99,
      },
      currents: {
        "LINE-001": 450,
        "LINE-002": 380,
        "TRANS-001": 520,
      },
      active_powers: {
        "TRANS-001": 120,
        "TRANS-002": 95,
        "LINE-001": 85,
      },
      reactive_powers: {
        "TRANS-001": 35,
        "TRANS-002": 28,
        "LINE-001": 22,
      },
      frequencies: {
        "BUS-001": 50.01,
        "BUS-002": 50.00,
        "BUS-003": 49.99,
      },
    },
    alarm_state: {
      active_alarms: [],
      alarm_counts: {
        "BUS-001": 0,
        "BUS-002": 0,
        "TRANS-001": 0,
      },
      alarm_severities: {},
    },
  };
}

/**
 * Generate mock status response for development
 */
export function createMockStatusResponse(): StatusResponse {
  return {
    timestamp: new Date().toISOString(),
    situation_level: "normal",
    overall_score: 0.2,
    confidence: 0.85,
    high_risk_nodes: [],
    recommendations: ["Grid operating normally", "Continue routine monitoring"],
  };
}

/**
 * Check if the API is available
 */
export async function checkApiAvailability(): Promise<boolean> {
  try {
    await situationApi.healthCheck();
    return true;
  } catch {
    return false;
  }
}

export default situationApi;
