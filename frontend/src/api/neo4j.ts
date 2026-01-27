/**
 * Neo4j API Client
 *
 * Provides typed interface for Neo4j Cypher query execution
 * and schema operations via the backend knowledge service.
 */

import { httpClient } from '../core/http';

// ============================================
// Types
// ============================================

/**
 * Neo4j node representation
 */
export interface Neo4jNode {
  id: string;
  labels: string[];
  properties: Record<string, unknown>;
}

/**
 * Neo4j relationship representation
 */
export interface Neo4jRelationship {
  id: string;
  type: string;
  startNodeId: string;
  endNodeId: string;
  properties: Record<string, unknown>;
}

/**
 * Graph data returned from Cypher queries
 */
export interface GraphData {
  nodes: Neo4jNode[];
  relationships: Neo4jRelationship[];
  metadata?: {
    executionTime: number;
    totalRows: number;
    plannerUsed?: string;
  };
}

/**
 * Parameters for Cypher query execution
 */
export interface CypherQueryParams {
  /** The Cypher query string */
  query: string;
  /** Optional query parameters */
  params?: Record<string, unknown>;
  /** Database name (optional, uses default if not specified) */
  database?: string;
  /** Timeout in milliseconds */
  timeout?: number;
}

/**
 * Schema information from Neo4j
 */
export interface Neo4jSchema {
  labels: string[];
  relationshipTypes: string[];
  propertyKeys: string[];
  indexes: Array<{
    name: string;
    labelsOrTypes: string[];
    properties: string[];
    type: string;
    state: string;
  }>;
  constraints: Array<{
    name: string;
    labelsOrTypes: string[];
    properties: string[];
    type: string;
  }>;
}

/**
 * Query execution result
 */
export interface QueryResult {
  success: boolean;
  data: GraphData;
  error?: string;
  warnings?: string[];
}

// ============================================
// Error Classes
// ============================================

/**
 * Error thrown when Neo4j query execution fails
 */
export class Neo4jQueryError extends Error {
  readonly code: string;
  readonly query?: string;
  readonly params?: Record<string, unknown>;

  constructor(
    message: string,
    code: string = 'QUERY_ERROR',
    query?: string,
    params?: Record<string, unknown>
  ) {
    super(message);
    this.name = 'Neo4jQueryError';
    this.code = code;
    this.query = query;
    this.params = params;
  }
}

/**
 * Error thrown when Neo4j connection fails
 */
export class Neo4jConnectionError extends Error {
  constructor(message: string = 'Failed to connect to Neo4j') {
    super(message);
    this.name = 'Neo4jConnectionError';
  }
}

// ============================================
// API Client
// ============================================

const NEO4J_API_BASE = '/api/v1/gmcp/knowledge';

/**
 * Neo4j API client for graph database operations
 */
export class Neo4jClient {
  private abortController: AbortController | null = null;

  /**
   * Execute a Cypher query and return graph data
   */
  async executeCypher(params: CypherQueryParams): Promise<QueryResult> {
    // Cancel any pending request
    this.cancelPendingRequest();
    this.abortController = new AbortController();

    try {
      const response = await httpClient.post<QueryResult>(
        `${NEO4J_API_BASE}/query`,
        {
          query: params.query,
          params: params.params || {},
          database: params.database,
          timeout: params.timeout || 30000,
        },
        {
          signal: this.abortController.signal,
        }
      );

      return response;
    } catch (error) {
      if (error instanceof Error && error.name === 'AbortError') {
        throw new Neo4jQueryError('Query was cancelled', 'CANCELLED', params.query);
      }

      if (error instanceof Error) {
        throw new Neo4jQueryError(
          error.message,
          'EXECUTION_ERROR',
          params.query,
          params.params
        );
      }

      throw new Neo4jQueryError(
        'Unknown error occurred',
        'UNKNOWN_ERROR',
        params.query,
        params.params
      );
    }
  }

  /**
   * Get Neo4j database schema information
   */
  async getSchema(): Promise<Neo4jSchema> {
    try {
      const response = await httpClient.get<Neo4jSchema>(
        `${NEO4J_API_BASE}/schema`
      );
      return response;
    } catch (error) {
      if (error instanceof Error) {
        throw new Neo4jConnectionError(error.message);
      }
      throw new Neo4jConnectionError();
    }
  }

  /**
   * Test connection to Neo4j
   */
  async testConnection(): Promise<boolean> {
    try {
      await httpClient.get(`${NEO4J_API_BASE}/health`);
      return true;
    } catch {
      return false;
    }
  }

  /**
   * Cancel any pending request
   */
  cancelPendingRequest(): void {
    if (this.abortController) {
      this.abortController.abort();
      this.abortController = null;
    }
  }
}

// ============================================
// Singleton Instance
// ============================================

export const neo4jClient = new Neo4jClient();

// ============================================
// Utility Functions
// ============================================

/**
 * Validate a Cypher query (basic client-side validation)
 */
export function validateCypherQuery(query: string): {
  valid: boolean;
  error?: string;
} {
  const trimmedQuery = query.trim();

  if (!trimmedQuery) {
    return { valid: false, error: 'Query cannot be empty' };
  }

  // Check for dangerous operations (optional safety check)
  const dangerousPatterns = [
    /\bDROP\b/i,
    /\bDELETE\s+FROM\b/i, // SQL-style delete
    /\bTRUNCATE\b/i,
  ];

  for (const pattern of dangerousPatterns) {
    if (pattern.test(trimmedQuery)) {
      return {
        valid: false,
        error: 'Query contains potentially dangerous operations',
      };
    }
  }

  // Basic syntax check - query should start with a valid clause
  const validStartClauses = [
    'MATCH',
    'CREATE',
    'MERGE',
    'OPTIONAL',
    'WITH',
    'CALL',
    'UNWIND',
    'RETURN',
    'LOAD',
  ];

  const firstWord = trimmedQuery.split(/\s+/)[0].toUpperCase();
  if (!validStartClauses.includes(firstWord)) {
    return {
      valid: false,
      error: `Query should start with a valid clause (${validStartClauses.join(', ')})`,
    };
  }

  return { valid: true };
}

/**
 * Format a Cypher query for display
 */
export function formatCypherQuery(query: string): string {
  const keywords = [
    'MATCH',
    'WHERE',
    'RETURN',
    'WITH',
    'OPTIONAL',
    'CREATE',
    'DELETE',
    'SET',
    'REMOVE',
    'MERGE',
    'ON',
    'LIMIT',
    'SKIP',
    'ORDER BY',
    'UNION',
    'UNWIND',
    'CALL',
    'YIELD',
    'FOREACH',
  ];

  let formatted = query;

  // Add newline before each keyword
  keywords.forEach((keyword) => {
    const regex = new RegExp(`\\b(${keyword})\\b`, 'gi');
    formatted = formatted.replace(regex, '\n$1');
  });

  // Clean up multiple newlines and trim
  formatted = formatted.replace(/\n{2,}/g, '\n').trim();

  return formatted;
}

export default neo4jClient;
