/**
 * useNeo4jQuery Hook Tests
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import type { ReactNode } from 'react';

// Create mock client for reuse
const mockNeo4jClient = {
  executeCypher: vi.fn(),
  getSchema: vi.fn(),
  testConnection: vi.fn(),
  cancelPendingRequest: vi.fn(),
};

// Mock the neo4j client
vi.mock('../../api/neo4j', () => {
  const Neo4jQueryErrorClass = class Neo4jQueryError extends Error {
    code: string;
    constructor(message: string, code: string = 'QUERY_ERROR') {
      super(message);
      this.name = 'Neo4jQueryError';
      this.code = code;
    }
  };

  return {
    neo4jClient: {
      executeCypher: vi.fn(),
      getSchema: vi.fn(),
      testConnection: vi.fn(),
      cancelPendingRequest: vi.fn(),
    },
    validateCypherQuery: (query: string) => {
      if (!query || !query.trim()) {
        return { valid: false, error: 'Query cannot be empty' };
      }
      return { valid: true };
    },
    Neo4jQueryError: Neo4jQueryErrorClass,
    default: {
      executeCypher: vi.fn(),
      getSchema: vi.fn(),
      testConnection: vi.fn(),
      cancelPendingRequest: vi.fn(),
    },
  };
});

import {
  useNeo4jQuery,
  useNeo4jMutation,
  useNeo4jSchema,
  useNeo4jHealth,
  neo4jQueryKeys,
} from '../../hooks/useNeo4jQuery';
import { neo4jClient } from '../../api/neo4j';

// ============================================
// Test Setup
// ============================================

function createTestQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
        gcTime: 0,
      },
      mutations: {
        retry: false,
      },
    },
  });
}

function createWrapper() {
  const queryClient = createTestQueryClient();
  return function Wrapper({ children }: { children: ReactNode }) {
    return (
      <QueryClientProvider client={queryClient}>
        {children}
      </QueryClientProvider>
    );
  };
}

// ============================================
// Query Keys Tests
// ============================================

describe('neo4jQueryKeys', () => {
  it('should generate correct query keys', () => {
    expect(neo4jQueryKeys.all).toEqual(['neo4j']);
    expect(neo4jQueryKeys.queries()).toEqual(['neo4j', 'query']);
    expect(neo4jQueryKeys.schema()).toEqual(['neo4j', 'schema']);
    expect(neo4jQueryKeys.health()).toEqual(['neo4j', 'health']);
  });

  it('should generate query key with params', () => {
    const query = 'MATCH (n) RETURN n';
    const params = { limit: 10 };
    const key = neo4jQueryKeys.query(query, params);

    expect(key).toEqual(['neo4j', 'query', { query, params }]);
  });
});

// ============================================
// useNeo4jQuery Tests
// ============================================

describe('useNeo4jQuery', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.clearAllMocks();
  });

  it('should return initial loading state', () => {
    const mockExecute = vi.mocked(neo4jClient.executeCypher);
    mockExecute.mockResolvedValueOnce({
      success: true,
      data: {
        nodes: [],
        relationships: [],
        metadata: { executionTime: 10, totalRows: 0 },
      },
    });

    const { result } = renderHook(
      () => useNeo4jQuery({ query: 'MATCH (n) RETURN n' }),
      { wrapper: createWrapper() }
    );

    expect(result.current.isLoading).toBe(true);
    expect(result.current.data).toBeUndefined();
  });

  it('should fetch data successfully', async () => {
    const mockData = {
      success: true,
      data: {
        nodes: [{ id: '1', labels: ['Device'], properties: { name: 'Test' } }],
        relationships: [],
        metadata: { executionTime: 23, totalRows: 1 },
      },
    };

    const mockExecute = vi.mocked(neo4jClient.executeCypher);
    mockExecute.mockResolvedValueOnce(mockData);

    const { result } = renderHook(
      () => useNeo4jQuery({ query: 'MATCH (n) RETURN n' }),
      { wrapper: createWrapper() }
    );

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(result.current.data).toEqual(mockData.data);
    expect(result.current.isLoading).toBe(false);
  });

  it('should handle query errors', async () => {
    const mockError = new Error('Query failed');
    const mockExecute = vi.mocked(neo4jClient.executeCypher);
    mockExecute.mockRejectedValueOnce(mockError);

    // Use a different query to avoid cache hits from previous tests
    const { result } = renderHook(
      () => useNeo4jQuery({ query: 'MATCH (n:Device) RETURN n LIMIT 1' }),
      { wrapper: createWrapper() }
    );

    await waitFor(
      () => {
        expect(result.current.isError).toBe(true);
      },
      { timeout: 3000 }
    );

    expect(result.current.error).toBeTruthy();
    expect(result.current.data).toBeUndefined();
  });

  it('should not execute when enabled is false', () => {
    const mockExecute = vi.mocked(neo4jClient.executeCypher);

    renderHook(
      () => useNeo4jQuery({ query: 'MATCH (n) RETURN n' }, { enabled: false }),
      { wrapper: createWrapper() }
    );

    expect(mockExecute).not.toHaveBeenCalled();
  });

  it('should return metadata when available', async () => {
    const mockData = {
      success: true,
      data: {
        nodes: [],
        relationships: [],
        metadata: { executionTime: 42, totalRows: 5 },
      },
    };

    const mockExecute = vi.mocked(neo4jClient.executeCypher);
    mockExecute.mockResolvedValueOnce(mockData);

    const { result } = renderHook(
      () => useNeo4jQuery({ query: 'MATCH (n) RETURN n' }),
      { wrapper: createWrapper() }
    );

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(result.current.metadata).toEqual({
      executionTime: 42,
      totalRows: 5,
    });
  });
});

// ============================================
// useNeo4jMutation Tests
// ============================================

describe('useNeo4jMutation', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('should execute mutation successfully', async () => {
    const mockData = {
      success: true,
      data: {
        nodes: [{ id: '1', labels: ['Device'], properties: {} }],
        relationships: [],
        metadata: { executionTime: 15, totalRows: 1 },
      },
    };

    const mockExecute = vi.mocked(neo4jClient.executeCypher);
    mockExecute.mockResolvedValueOnce(mockData);

    const { result } = renderHook(() => useNeo4jMutation(), {
      wrapper: createWrapper(),
    });

    expect(result.current.isPending).toBe(false);

    const executePromise = result.current.execute({
      query: 'CREATE (n:Device) RETURN n',
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    const data = await executePromise;
    expect(data).toEqual(mockData);
  });

  it('should handle mutation errors', async () => {
    const mockError = new Error('Create failed');
    const mockExecute = vi.mocked(neo4jClient.executeCypher);
    mockExecute.mockRejectedValueOnce(mockError);

    const onError = vi.fn();
    const { result } = renderHook(() => useNeo4jMutation({ onError }), {
      wrapper: createWrapper(),
    });

    try {
      await result.current.execute({ query: 'INVALID' });
    } catch {
      // Expected to throw
    }

    await waitFor(() => {
      expect(result.current.isError).toBe(true);
    });

    expect(onError).toHaveBeenCalled();
  });

  it('should call onSuccess callback', async () => {
    const mockData = {
      success: true,
      data: { nodes: [], relationships: [], metadata: { executionTime: 10, totalRows: 0 } },
    };

    const mockExecute = vi.mocked(neo4jClient.executeCypher);
    mockExecute.mockResolvedValueOnce(mockData);

    const onSuccess = vi.fn();
    const { result } = renderHook(() => useNeo4jMutation({ onSuccess }), {
      wrapper: createWrapper(),
    });

    await result.current.execute({ query: 'MATCH (n) RETURN n' });

    await waitFor(() => {
      expect(onSuccess).toHaveBeenCalledWith(mockData);
    });
  });

  it('should reset mutation state', async () => {
    const mockData = {
      success: true,
      data: { nodes: [], relationships: [], metadata: { executionTime: 10, totalRows: 0 } },
    };

    const mockExecute = vi.mocked(neo4jClient.executeCypher);
    mockExecute.mockResolvedValueOnce(mockData);

    const { result } = renderHook(() => useNeo4jMutation(), {
      wrapper: createWrapper(),
    });

    await result.current.execute({ query: 'MATCH (n) RETURN n' });

    await waitFor(() => {
      expect(result.current.data).toBeDefined();
    });

    result.current.reset();

    await waitFor(() => {
      expect(result.current.data).toBeUndefined();
      expect(result.current.isSuccess).toBe(false);
    });
  });
});

// ============================================
// useNeo4jSchema Tests
// ============================================

describe('useNeo4jSchema', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('should fetch schema successfully', async () => {
    const mockSchema = {
      labels: ['Device', 'Station'],
      relationshipTypes: ['LOCATED_IN'],
      propertyKeys: ['name', 'id'],
      indexes: [],
      constraints: [],
    };

    const mockGetSchema = vi.mocked(neo4jClient.getSchema);
    mockGetSchema.mockResolvedValueOnce(mockSchema);

    const { result } = renderHook(() => useNeo4jSchema(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(result.current.data).toEqual(mockSchema);
  });

  it('should not fetch when disabled', () => {
    const mockGetSchema = vi.mocked(neo4jClient.getSchema);

    renderHook(() => useNeo4jSchema(false), {
      wrapper: createWrapper(),
    });

    expect(mockGetSchema).not.toHaveBeenCalled();
  });
});

// ============================================
// useNeo4jHealth Tests
// ============================================

describe('useNeo4jHealth', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('should return true when connection is healthy', async () => {
    const mockTestConnection = vi.mocked(neo4jClient.testConnection);
    mockTestConnection.mockResolvedValueOnce(true);

    const { result } = renderHook(() => useNeo4jHealth(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(result.current.data).toBe(true);
  });

  it('should return false when connection fails', async () => {
    const mockTestConnection = vi.mocked(neo4jClient.testConnection);
    mockTestConnection.mockResolvedValueOnce(false);

    const { result } = renderHook(() => useNeo4jHealth(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(result.current.data).toBe(false);
  });
});
