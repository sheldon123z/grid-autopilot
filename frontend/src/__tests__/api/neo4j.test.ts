/**
 * Neo4j API Client Tests
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';

// Mock the httpClient before importing neo4j module
vi.mock('../../core/http', () => ({
  httpClient: {
    post: vi.fn(),
    get: vi.fn(),
  },
}));

import {
  Neo4jClient,
  Neo4jQueryError,
  Neo4jConnectionError,
  validateCypherQuery,
  formatCypherQuery,
  type CypherQueryParams,
  type QueryResult,
  type Neo4jSchema,
} from '../../api/neo4j';
import { httpClient } from '../../core/http';

// ============================================
// Test Setup
// ============================================

describe('Neo4jClient', () => {
  let client: Neo4jClient;

  beforeEach(() => {
    vi.clearAllMocks();
    client = new Neo4jClient();
  });

  afterEach(() => {
    client.cancelPendingRequest();
  });

  // ============================================
  // executeCypher Tests
  // ============================================

  describe('executeCypher', () => {
    it('should execute query successfully', async () => {
      const mockResult: QueryResult = {
        success: true,
        data: {
          nodes: [
            { id: '1', labels: ['Device'], properties: { name: 'Test' } },
          ],
          relationships: [],
          metadata: { executionTime: 23, totalRows: 1 },
        },
      };

      vi.mocked(httpClient.post).mockResolvedValueOnce(mockResult);

      const params: CypherQueryParams = {
        query: 'MATCH (n) RETURN n LIMIT 10',
      };

      const result = await client.executeCypher(params);

      expect(result).toEqual(mockResult);
      expect(httpClient.post).toHaveBeenCalledWith(
        '/api/v1/gmcp/knowledge/query',
        {
          query: params.query,
          params: {},
          database: undefined,
          timeout: 30000,
        },
        expect.objectContaining({
          signal: expect.any(AbortSignal),
        })
      );
    });

    it('should pass query parameters to API', async () => {
      const mockResult: QueryResult = {
        success: true,
        data: { nodes: [], relationships: [] },
      };

      vi.mocked(httpClient.post).mockResolvedValueOnce(mockResult);

      const params: CypherQueryParams = {
        query: 'MATCH (n) WHERE n.name = $name RETURN n',
        params: { name: 'Test' },
        database: 'neo4j',
        timeout: 60000,
      };

      await client.executeCypher(params);

      expect(httpClient.post).toHaveBeenCalledWith(
        '/api/v1/gmcp/knowledge/query',
        {
          query: params.query,
          params: { name: 'Test' },
          database: 'neo4j',
          timeout: 60000,
        },
        expect.any(Object)
      );
    });

    it('should throw Neo4jQueryError on API error', async () => {
      vi.mocked(httpClient.post).mockRejectedValueOnce(new Error('API Error'));

      const params: CypherQueryParams = {
        query: 'INVALID QUERY',
      };

      await expect(client.executeCypher(params)).rejects.toThrow(
        Neo4jQueryError
      );

      try {
        await client.executeCypher(params);
      } catch (error) {
        expect(error).toBeInstanceOf(Neo4jQueryError);
        expect((error as Neo4jQueryError).code).toBe('EXECUTION_ERROR');
        expect((error as Neo4jQueryError).query).toBe(params.query);
      }
    });

    it('should handle abort errors', async () => {
      const abortError = new Error('Aborted');
      abortError.name = 'AbortError';
      vi.mocked(httpClient.post).mockRejectedValueOnce(abortError);

      const params: CypherQueryParams = {
        query: 'MATCH (n) RETURN n',
      };

      await expect(client.executeCypher(params)).rejects.toThrow(
        Neo4jQueryError
      );

      try {
        await client.executeCypher(params);
      } catch (error) {
        expect((error as Neo4jQueryError).code).toBe('CANCELLED');
      }
    });

    it('should handle unknown errors', async () => {
      vi.mocked(httpClient.post).mockRejectedValueOnce('string error');

      const params: CypherQueryParams = {
        query: 'MATCH (n) RETURN n',
      };

      await expect(client.executeCypher(params)).rejects.toThrow(
        Neo4jQueryError
      );

      try {
        await client.executeCypher(params);
      } catch (error) {
        expect((error as Neo4jQueryError).code).toBe('UNKNOWN_ERROR');
      }
    });

    it('should cancel previous request when executing new query', async () => {
      const mockResult: QueryResult = {
        success: true,
        data: { nodes: [], relationships: [] },
      };

      vi.mocked(httpClient.post).mockResolvedValue(mockResult);

      // Execute first query
      const promise1 = client.executeCypher({ query: 'MATCH (n) RETURN n' });

      // Execute second query immediately
      const promise2 = client.executeCypher({ query: 'MATCH (m) RETURN m' });

      // Both should complete (though first may be aborted)
      await Promise.allSettled([promise1, promise2]);

      // API should have been called twice
      expect(httpClient.post).toHaveBeenCalledTimes(2);
    });
  });

  // ============================================
  // getSchema Tests
  // ============================================

  describe('getSchema', () => {
    it('should fetch schema successfully', async () => {
      const mockSchema: Neo4jSchema = {
        labels: ['Device', 'Station', 'Line'],
        relationshipTypes: ['CONNECTED_TO', 'LOCATED_IN'],
        propertyKeys: ['name', 'id', 'voltage'],
        indexes: [
          {
            name: 'device_name_idx',
            labelsOrTypes: ['Device'],
            properties: ['name'],
            type: 'BTREE',
            state: 'ONLINE',
          },
        ],
        constraints: [
          {
            name: 'device_id_unique',
            labelsOrTypes: ['Device'],
            properties: ['id'],
            type: 'UNIQUENESS',
          },
        ],
      };

      vi.mocked(httpClient.get).mockResolvedValueOnce(mockSchema);

      const result = await client.getSchema();

      expect(result).toEqual(mockSchema);
      expect(httpClient.get).toHaveBeenCalledWith(
        '/api/v1/gmcp/knowledge/schema'
      );
    });

    it('should throw Neo4jConnectionError on failure', async () => {
      vi.mocked(httpClient.get).mockRejectedValueOnce(
        new Error('Connection refused')
      );

      await expect(client.getSchema()).rejects.toThrow(Neo4jConnectionError);
    });

    it('should throw Neo4jConnectionError with default message for unknown errors', async () => {
      vi.mocked(httpClient.get).mockRejectedValueOnce('unknown error');

      try {
        await client.getSchema();
        expect.fail('Should have thrown an error');
      } catch (error) {
        expect(error).toBeInstanceOf(Neo4jConnectionError);
        expect((error as Neo4jConnectionError).message).toBe(
          'Failed to connect to Neo4j'
        );
      }
    });
  });

  // ============================================
  // testConnection Tests
  // ============================================

  describe('testConnection', () => {
    it('should return true when connection is healthy', async () => {
      vi.mocked(httpClient.get).mockResolvedValueOnce({ status: 'ok' });

      const result = await client.testConnection();

      expect(result).toBe(true);
      expect(httpClient.get).toHaveBeenCalledWith(
        '/api/v1/gmcp/knowledge/health'
      );
    });

    it('should return false when connection fails', async () => {
      vi.mocked(httpClient.get).mockRejectedValueOnce(new Error('timeout'));

      const result = await client.testConnection();

      expect(result).toBe(false);
    });
  });

  // ============================================
  // cancelPendingRequest Tests
  // ============================================

  describe('cancelPendingRequest', () => {
    it('should not throw when no pending request', () => {
      expect(() => client.cancelPendingRequest()).not.toThrow();
    });

    it('should cancel pending request', async () => {
      vi.mocked(httpClient.post).mockImplementation(
        () =>
          new Promise((resolve) =>
            setTimeout(
              () =>
                resolve({
                  success: true,
                  data: { nodes: [], relationships: [] },
                }),
              1000
            )
          )
      );

      // Start a query
      const queryPromise = client.executeCypher({
        query: 'MATCH (n) RETURN n',
      });

      // Cancel it
      client.cancelPendingRequest();

      // The promise should still resolve/reject (implementation dependent)
      await expect(queryPromise).resolves.toBeDefined();
    });
  });
});

// ============================================
// Neo4jQueryError Tests
// ============================================

describe('Neo4jQueryError', () => {
  it('should create error with all properties', () => {
    const error = new Neo4jQueryError(
      'Query failed',
      'SYNTAX_ERROR',
      'INVALID',
      { param: 'value' }
    );

    expect(error.message).toBe('Query failed');
    expect(error.name).toBe('Neo4jQueryError');
    expect(error.code).toBe('SYNTAX_ERROR');
    expect(error.query).toBe('INVALID');
    expect(error.params).toEqual({ param: 'value' });
  });

  it('should use default code when not provided', () => {
    const error = new Neo4jQueryError('Query failed');

    expect(error.code).toBe('QUERY_ERROR');
    expect(error.query).toBeUndefined();
    expect(error.params).toBeUndefined();
  });
});

// ============================================
// Neo4jConnectionError Tests
// ============================================

describe('Neo4jConnectionError', () => {
  it('should create error with custom message', () => {
    const error = new Neo4jConnectionError('Custom connection error');

    expect(error.message).toBe('Custom connection error');
    expect(error.name).toBe('Neo4jConnectionError');
  });

  it('should use default message when not provided', () => {
    const error = new Neo4jConnectionError();

    expect(error.message).toBe('Failed to connect to Neo4j');
  });
});

// ============================================
// validateCypherQuery Tests
// ============================================

describe('validateCypherQuery', () => {
  it('should return valid for correct queries', () => {
    const validQueries = [
      'MATCH (n) RETURN n',
      'CREATE (n:Person {name: "John"})',
      'MERGE (n:Device {id: $id})',
      'OPTIONAL MATCH (n)-[r]->(m) RETURN n, r, m',
      'WITH 1 AS num RETURN num',
      'CALL db.labels() YIELD label RETURN label',
      'UNWIND [1, 2, 3] AS x RETURN x',
      'RETURN 1',
      'LOAD CSV FROM "file.csv" AS line RETURN line',
    ];

    validQueries.forEach((query) => {
      const result = validateCypherQuery(query);
      expect(result.valid).toBe(true);
      expect(result.error).toBeUndefined();
    });
  });

  it('should return invalid for empty query', () => {
    const result = validateCypherQuery('');

    expect(result.valid).toBe(false);
    expect(result.error).toBe('Query cannot be empty');
  });

  it('should return invalid for whitespace-only query', () => {
    const result = validateCypherQuery('   \n\t  ');

    expect(result.valid).toBe(false);
    expect(result.error).toBe('Query cannot be empty');
  });

  it('should return invalid for dangerous operations', () => {
    const dangerousQueries = [
      'DROP DATABASE neo4j',
      'DELETE FROM users',
      'TRUNCATE TABLE data',
    ];

    dangerousQueries.forEach((query) => {
      const result = validateCypherQuery(query);
      expect(result.valid).toBe(false);
      expect(result.error).toContain('dangerous');
    });
  });

  it('should return invalid for queries not starting with valid clause', () => {
    const invalidQueries = ['SELECT * FROM users', 'INSERT INTO users VALUES'];

    invalidQueries.forEach((query) => {
      const result = validateCypherQuery(query);
      expect(result.valid).toBe(false);
      expect(result.error).toContain('should start with a valid clause');
    });
  });

  it('should allow Cypher DELETE (not SQL DELETE FROM)', () => {
    // Cypher uses DELETE differently from SQL
    const result = validateCypherQuery('MATCH (n) DELETE n');
    expect(result.valid).toBe(true);
  });
});

// ============================================
// formatCypherQuery Tests
// ============================================

describe('formatCypherQuery', () => {
  it('should add newlines before keywords', () => {
    const query = 'MATCH (n) WHERE n.name = "Test" RETURN n LIMIT 10';
    const formatted = formatCypherQuery(query);

    expect(formatted).toContain('\nWHERE');
    expect(formatted).toContain('\nRETURN');
    expect(formatted).toContain('\nLIMIT');
  });

  it('should handle query with multiple clauses', () => {
    const query =
      'MATCH (n) OPTIONAL MATCH (n)-[r]->(m) WITH n, collect(m) AS related RETURN n, related ORDER BY n.name SKIP 5 LIMIT 10';
    const formatted = formatCypherQuery(query);

    expect(formatted).toContain('MATCH');
    expect(formatted).toContain('\nOPTIONAL');
    expect(formatted).toContain('\nWITH');
    expect(formatted).toContain('\nRETURN');
    expect(formatted).toContain('\nORDER BY');
    expect(formatted).toContain('\nSKIP');
    expect(formatted).toContain('\nLIMIT');
  });

  it('should clean up multiple newlines', () => {
    const query = 'MATCH (n)\n\n\nRETURN n';
    const formatted = formatCypherQuery(query);

    expect(formatted).not.toContain('\n\n');
  });

  it('should trim whitespace', () => {
    const query = '  MATCH (n) RETURN n  ';
    const formatted = formatCypherQuery(query);

    expect(formatted).not.toMatch(/^\s/);
    expect(formatted).not.toMatch(/\s$/);
  });

  it('should handle CREATE and MERGE', () => {
    const query = 'CREATE (n:Person) SET n.name = "John" MERGE (m:Company)';
    const formatted = formatCypherQuery(query);

    expect(formatted).toContain('CREATE');
    expect(formatted).toContain('\nSET');
    expect(formatted).toContain('\nMERGE');
  });

  it('should handle UNWIND and FOREACH', () => {
    const query =
      'UNWIND [1,2,3] AS x FOREACH (i IN range(1,3) | CREATE (n:Num {val: i})) RETURN x';
    const formatted = formatCypherQuery(query);

    expect(formatted).toContain('UNWIND');
    expect(formatted).toContain('\nFOREACH');
    expect(formatted).toContain('\nRETURN');
  });

  it('should handle CALL and YIELD', () => {
    const query = 'CALL db.labels() YIELD label RETURN label';
    const formatted = formatCypherQuery(query);

    expect(formatted).toContain('CALL');
    expect(formatted).toContain('\nYIELD');
    expect(formatted).toContain('\nRETURN');
  });
});
