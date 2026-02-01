/**
 * useNeo4jQuery Hook
 *
 * React Query wrapper for Neo4j Cypher query execution.
 * Provides caching, loading states, and error handling.
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useCallback, useMemo } from 'react';
import {
  neo4jClient,
  type CypherQueryParams,
  type QueryResult,
  type GraphData,
  type Neo4jSchema,
  Neo4jQueryError,
  validateCypherQuery,
} from '../api/neo4j';

// ============================================
// Query Keys
// ============================================

export const neo4jQueryKeys = {
  all: ['neo4j'] as const,
  queries: () => [...neo4jQueryKeys.all, 'query'] as const,
  query: (query: string, params?: Record<string, unknown>) =>
    [...neo4jQueryKeys.queries(), { query, params }] as const,
  schema: () => [...neo4jQueryKeys.all, 'schema'] as const,
  health: () => [...neo4jQueryKeys.all, 'health'] as const,
};

// ============================================
// Types
// ============================================

export interface UseNeo4jQueryOptions {
  /** Whether to enable the query (default: true) */
  enabled?: boolean;
  /** Stale time in milliseconds (default: 5 minutes) */
  staleTime?: number;
  /** Cache time in milliseconds (default: 30 minutes) */
  cacheTime?: number;
  /** Callback on successful query */
  onSuccess?: (data: QueryResult) => void;
  /** Callback on error */
  onError?: (error: Neo4jQueryError) => void;
  /** Retry on failure (default: 1) */
  retry?: number;
  /** Refetch on window focus (default: false) */
  refetchOnWindowFocus?: boolean;
}

export interface UseNeo4jQueryResult {
  /** The query result data */
  data: GraphData | undefined;
  /** Whether the query is loading */
  isLoading: boolean;
  /** Whether the query is fetching (including background refetch) */
  isFetching: boolean;
  /** Error from the query */
  error: Neo4jQueryError | null;
  /** Whether the query succeeded */
  isSuccess: boolean;
  /** Whether the query failed */
  isError: boolean;
  /** Refetch the query */
  refetch: () => void;
  /** Query metadata */
  metadata: QueryResult['data']['metadata'] | undefined;
}

export interface UseNeo4jMutationResult {
  /** Execute a Cypher query */
  execute: (params: CypherQueryParams) => Promise<QueryResult>;
  /** The mutation result data */
  data: QueryResult | undefined;
  /** Whether the mutation is pending */
  isPending: boolean;
  /** Error from the mutation */
  error: Neo4jQueryError | null;
  /** Whether the mutation succeeded */
  isSuccess: boolean;
  /** Whether the mutation failed */
  isError: boolean;
  /** Reset the mutation state */
  reset: () => void;
}

// ============================================
// Hooks
// ============================================

/**
 * Hook for executing and caching Neo4j Cypher queries
 *
 * @example
 * ```tsx
 * function GraphView() {
 *   const { data, isLoading, error } = useNeo4jQuery({
 *     query: 'MATCH (n)-[r]->(m) RETURN n, r, m LIMIT 25',
 *   });
 *
 *   if (isLoading) return <Spinner />;
 *   if (error) return <Error message={error.message} />;
 *   return <GraphVisualization data={data} />;
 * }
 * ```
 */
export function useNeo4jQuery(
  params: CypherQueryParams,
  options: UseNeo4jQueryOptions = {}
): UseNeo4jQueryResult {
  const {
    enabled = true,
    staleTime = 5 * 60 * 1000, // 5 minutes
    cacheTime = 30 * 60 * 1000, // 30 minutes
    onSuccess,
    onError,
    retry = 1,
    refetchOnWindowFocus = false,
  } = options;

  // Validate query before executing
  const validation = useMemo(
    () => validateCypherQuery(params.query),
    [params.query]
  );

  const query = useQuery({
    queryKey: neo4jQueryKeys.query(params.query, params.params),
    queryFn: async () => {
      if (!validation.valid) {
        throw new Neo4jQueryError(
          validation.error || 'Invalid query',
          'VALIDATION_ERROR',
          params.query
        );
      }
      return neo4jClient.executeCypher(params);
    },
    enabled: enabled && validation.valid,
    staleTime,
    gcTime: cacheTime,
    retry,
    refetchOnWindowFocus,
  });

  // Handle callbacks
  useMemo(() => {
    if (query.isSuccess && query.data) {
      onSuccess?.(query.data);
    }
  }, [query.isSuccess, query.data, onSuccess]);

  useMemo(() => {
    if (query.isError && query.error) {
      onError?.(query.error as Neo4jQueryError);
    }
  }, [query.isError, query.error, onError]);

  return {
    data: query.data?.data,
    isLoading: query.isLoading,
    isFetching: query.isFetching,
    error: query.error as Neo4jQueryError | null,
    isSuccess: query.isSuccess,
    isError: query.isError,
    refetch: query.refetch,
    metadata: query.data?.data.metadata,
  };
}

/**
 * Hook for executing Neo4j queries on demand (mutations)
 * Use when you need to execute queries imperatively
 *
 * @example
 * ```tsx
 * function QueryEditor() {
 *   const { execute, isPending, error } = useNeo4jMutation();
 *
 *   const handleSubmit = async () => {
 *     const result = await execute({ query: cypherQuery });
 *     console.log(result);
 *   };
 *
 *   return <button onClick={handleSubmit}>Execute</button>;
 * }
 * ```
 */
export function useNeo4jMutation(
  options: {
    onSuccess?: (data: QueryResult) => void;
    onError?: (error: Neo4jQueryError) => void;
  } = {}
): UseNeo4jMutationResult {
  const queryClient = useQueryClient();

  const mutation = useMutation({
    mutationFn: async (params: CypherQueryParams) => {
      const validation = validateCypherQuery(params.query);
      if (!validation.valid) {
        throw new Neo4jQueryError(
          validation.error || 'Invalid query',
          'VALIDATION_ERROR',
          params.query
        );
      }
      return neo4jClient.executeCypher(params);
    },
    onSuccess: (data, variables) => {
      // Update cache with the result
      queryClient.setQueryData(
        neo4jQueryKeys.query(variables.query, variables.params),
        data
      );
      options.onSuccess?.(data);
    },
    onError: (error) => {
      options.onError?.(error as Neo4jQueryError);
    },
  });

  const execute = useCallback(
    (params: CypherQueryParams) => mutation.mutateAsync(params),
    [mutation]
  );

  return {
    execute,
    data: mutation.data,
    isPending: mutation.isPending,
    error: mutation.error as Neo4jQueryError | null,
    isSuccess: mutation.isSuccess,
    isError: mutation.isError,
    reset: mutation.reset,
  };
}

/**
 * Hook for fetching Neo4j database schema
 */
export function useNeo4jSchema(enabled = true) {
  return useQuery({
    queryKey: neo4jQueryKeys.schema(),
    queryFn: () => neo4jClient.getSchema(),
    enabled,
    staleTime: 10 * 60 * 1000, // 10 minutes
    gcTime: 60 * 60 * 1000, // 1 hour
  });
}

/**
 * Hook for checking Neo4j connection health
 */
export function useNeo4jHealth() {
  return useQuery({
    queryKey: neo4jQueryKeys.health(),
    queryFn: () => neo4jClient.testConnection(),
    staleTime: 30 * 1000, // 30 seconds
    gcTime: 60 * 1000, // 1 minute
    retry: 0,
  });
}

/**
 * Hook for invalidating Neo4j query cache
 */
export function useInvalidateNeo4jQueries() {
  const queryClient = useQueryClient();

  return useCallback(() => {
    queryClient.invalidateQueries({ queryKey: neo4jQueryKeys.queries() });
  }, [queryClient]);
}

export default useNeo4jQuery;
