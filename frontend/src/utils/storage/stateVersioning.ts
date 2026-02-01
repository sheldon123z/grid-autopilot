/**
 * State Versioning and Migration System
 *
 * 状态版本控制和迁移工具
 * 支持状态结构升级、向后兼容和数据迁移
 */

// ============================================
// Types
// ============================================

export interface StateVersion {
  /** Version number (semver-like: major.minor) */
  version: number;
  /** Timestamp when state was last updated */
  updatedAt: number;
  /** Previous version (for rollback) */
  previousVersion?: number;
}

export interface Migration<T = unknown> {
  /** From version */
  from: number;
  /** To version */
  to: number;
  /** Migration function */
  migrate: (state: T) => T;
  /** Rollback function (optional) */
  rollback?: (state: T) => T;
  /** Description of changes */
  description: string;
}

export interface VersionedState<T> {
  /** The actual state data */
  data: T;
  /** Version information */
  _version: StateVersion;
}

export interface VersioningOptions<T> {
  /** Current version number */
  currentVersion: number;
  /** List of migrations */
  migrations: Migration<T>[];
  /** State key for storage */
  stateKey: string;
  /** Callback when migration happens */
  onMigration?: (from: number, to: number) => void;
  /** Callback on migration error */
  onMigrationError?: (error: Error, from: number, to: number) => void;
}

// ============================================
// State Versioning Manager
// ============================================

/**
 * Manages state versioning and migrations
 */
export class StateVersioningManager<T> {
  private options: VersioningOptions<T>;
  private migrationsMap: Map<string, Migration<T>>;

  constructor(options: VersioningOptions<T>) {
    this.options = options;
    this.migrationsMap = new Map();

    // Build migration map
    options.migrations.forEach((migration) => {
      const key = `${migration.from}->${migration.to}`;
      this.migrationsMap.set(key, migration);
    });
  }

  /**
   * Get migration path from one version to another
   */
  getMigrationPath(from: number, to: number): Migration<T>[] {
    const path: Migration<T>[] = [];
    let current = from;

    while (current < to) {
      // Find next migration
      const next = current + 1;
      const key = `${current}->${next}`;
      const migration = this.migrationsMap.get(key);

      if (!migration) {
        throw new Error(`No migration found from version ${current} to ${next}`);
      }

      path.push(migration);
      current = next;
    }

    return path;
  }

  /**
   * Migrate state from one version to current
   */
  migrate(state: VersionedState<T> | T, fromVersion?: number): VersionedState<T> {
    // Handle unversioned state (legacy)
    let currentState: T;
    let version: number;

    if (this.isVersionedState(state)) {
      currentState = state.data;
      version = state._version.version;
    } else {
      currentState = state;
      version = fromVersion ?? 0;
    }

    // No migration needed
    if (version >= this.options.currentVersion) {
      return {
        data: currentState,
        _version: {
          version: this.options.currentVersion,
          updatedAt: Date.now(),
          previousVersion: version !== this.options.currentVersion ? version : undefined,
        },
      };
    }

    // Get migration path
    const migrations = this.getMigrationPath(version, this.options.currentVersion);

    // Apply migrations
    let migratedState = currentState;
    for (const migration of migrations) {
      try {
        migratedState = migration.migrate(migratedState);
        this.options.onMigration?.(migration.from, migration.to);
      } catch (error) {
        this.options.onMigrationError?.(
          error instanceof Error ? error : new Error(String(error)),
          migration.from,
          migration.to
        );
        throw error;
      }
    }

    return {
      data: migratedState,
      _version: {
        version: this.options.currentVersion,
        updatedAt: Date.now(),
        previousVersion: version,
      },
    };
  }

  /**
   * Check if state is versioned
   */
  isVersionedState(state: unknown): state is VersionedState<T> {
    return (
      typeof state === "object" &&
      state !== null &&
      "_version" in state &&
      typeof (state as VersionedState<T>)._version?.version === "number"
    );
  }

  /**
   * Wrap state with version info
   */
  wrapState(state: T): VersionedState<T> {
    return {
      data: state,
      _version: {
        version: this.options.currentVersion,
        updatedAt: Date.now(),
      },
    };
  }

  /**
   * Unwrap versioned state
   */
  unwrapState(versionedState: VersionedState<T>): T {
    return versionedState.data;
  }

  /**
   * Get current version
   */
  getCurrentVersion(): number {
    return this.options.currentVersion;
  }
}

// ============================================
// Chat Store Migrations
// ============================================

/**
 * Chat store state type for migrations
 */
export interface ChatStoreState {
  activeSessionId?: string | null;
  sessions?: Array<{
    id: string;
    title: string;
    [key: string]: unknown;
  }>;
  messages?: Record<string, unknown[]>;
  knowledgeBase?: {
    selectedDatasetIds?: string[];
    isPanelOpen?: boolean;
    [key: string]: unknown;
  };
  ollama?: {
    autoStart?: boolean;
    [key: string]: unknown;
  };
  [key: string]: unknown;
}

/**
 * Define chat store migrations
 */
export const chatStoreMigrations: Migration<ChatStoreState>[] = [
  // Version 0 -> 1: Initial structure
  {
    from: 0,
    to: 1,
    description: "Initial state structure with knowledge base support",
    migrate: (state) => ({
      ...state,
      knowledgeBase: state.knowledgeBase || {
        selectedDatasetIds: [],
        isPanelOpen: false,
      },
    }),
  },
  // Version 1 -> 2: Add message limits
  {
    from: 1,
    to: 2,
    description: "Add message persistence limits (100 per session)",
    migrate: (state) => {
      const MAX_MESSAGES_PER_SESSION = 100;
      const limitedMessages: Record<string, unknown[]> = {};

      if (state.messages) {
        Object.entries(state.messages).forEach(([sessionId, messages]) => {
          if (Array.isArray(messages) && messages.length > MAX_MESSAGES_PER_SESSION) {
            // Keep most recent messages
            limitedMessages[sessionId] = messages.slice(-MAX_MESSAGES_PER_SESSION);
          } else {
            limitedMessages[sessionId] = messages;
          }
        });
      }

      return {
        ...state,
        messages: limitedMessages,
      };
    },
  },
  // Version 2 -> 3: Add offline support
  {
    from: 2,
    to: 3,
    description: "Add offline queue state",
    migrate: (state) => ({
      ...state,
      offline: {
        isOffline: false,
        pendingCount: 0,
        isProcessing: false,
        lastSyncAt: null,
      },
    }),
  },
];

/**
 * Current chat store version
 */
export const CHAT_STORE_VERSION = 3;

/**
 * Create chat store versioning manager
 */
export function createChatStoreVersioning(): StateVersioningManager<ChatStoreState> {
  return new StateVersioningManager({
    currentVersion: CHAT_STORE_VERSION,
    migrations: chatStoreMigrations,
    stateKey: "grid-chat-storage",
    onMigration: (from, to) => {
      console.log(`[StateVersioning] Migrated chat store from v${from} to v${to}`);
    },
    onMigrationError: (error, from, to) => {
      console.error(`[StateVersioning] Migration failed from v${from} to v${to}:`, error);
    },
  });
}

// ============================================
// State Consistency Checker
// ============================================

export interface ConsistencyCheckResult {
  /** Whether state is consistent */
  isConsistent: boolean;
  /** List of issues found */
  issues: ConsistencyIssue[];
  /** Timestamp of check */
  checkedAt: number;
}

export interface ConsistencyIssue {
  /** Issue type */
  type: "missing_reference" | "orphan_data" | "invalid_value" | "stale_data";
  /** Description of issue */
  description: string;
  /** Path to problematic data */
  path: string;
  /** Suggested fix */
  suggestion?: string;
  /** Whether auto-fix is available */
  autoFixable: boolean;
}

export interface ConsistencyChecker<T> {
  /** Check name */
  name: string;
  /** Check function */
  check: (state: T) => ConsistencyIssue[];
  /** Fix function (optional) */
  fix?: (state: T) => T;
}

/**
 * State consistency checker
 */
export class StateConsistencyManager<T> {
  private checkers: ConsistencyChecker<T>[] = [];

  /**
   * Register a consistency checker
   */
  register(checker: ConsistencyChecker<T>): void {
    this.checkers.push(checker);
  }

  /**
   * Run all consistency checks
   */
  check(state: T): ConsistencyCheckResult {
    const issues: ConsistencyIssue[] = [];

    for (const checker of this.checkers) {
      try {
        const checkerIssues = checker.check(state);
        issues.push(...checkerIssues);
      } catch (error) {
        issues.push({
          type: "invalid_value",
          description: `Checker "${checker.name}" failed: ${error instanceof Error ? error.message : String(error)}`,
          path: checker.name,
          autoFixable: false,
        });
      }
    }

    return {
      isConsistent: issues.length === 0,
      issues,
      checkedAt: Date.now(),
    };
  }

  /**
   * Attempt to fix all auto-fixable issues
   */
  fix(state: T): { state: T; fixedCount: number } {
    let currentState = state;
    let fixedCount = 0;

    for (const checker of this.checkers) {
      if (checker.fix) {
        try {
          const issues = checker.check(currentState);
          if (issues.some((i) => i.autoFixable)) {
            currentState = checker.fix(currentState);
            fixedCount++;
          }
        } catch {
          // Skip failed fixes
        }
      }
    }

    return { state: currentState, fixedCount };
  }
}

/**
 * Create chat store consistency checker
 */
export function createChatStoreConsistencyChecker(): StateConsistencyManager<ChatStoreState> {
  const manager = new StateConsistencyManager<ChatStoreState>();

  // Check: Active session exists in sessions list
  manager.register({
    name: "activeSessionExists",
    check: (state) => {
      const issues: ConsistencyIssue[] = [];
      if (state.activeSessionId && state.sessions) {
        const exists = state.sessions.some((s) => s.id === state.activeSessionId);
        if (!exists) {
          issues.push({
            type: "missing_reference",
            description: `Active session "${state.activeSessionId}" not found in sessions list`,
            path: "activeSessionId",
            suggestion: "Clear active session or restore session",
            autoFixable: true,
          });
        }
      }
      return issues;
    },
    fix: (state) => ({
      ...state,
      activeSessionId: state.sessions?.[0]?.id ?? null,
    }),
  });

  // Check: Orphan messages (messages for non-existent sessions)
  manager.register({
    name: "orphanMessages",
    check: (state) => {
      const issues: ConsistencyIssue[] = [];
      if (state.messages && state.sessions) {
        const sessionIds = new Set(state.sessions.map((s) => s.id));
        Object.keys(state.messages).forEach((sessionId) => {
          if (!sessionIds.has(sessionId)) {
            issues.push({
              type: "orphan_data",
              description: `Messages exist for non-existent session "${sessionId}"`,
              path: `messages.${sessionId}`,
              suggestion: "Remove orphan messages",
              autoFixable: true,
            });
          }
        });
      }
      return issues;
    },
    fix: (state) => {
      if (!state.messages || !state.sessions) return state;
      const sessionIds = new Set(state.sessions.map((s) => s.id));
      const cleanedMessages: Record<string, unknown[]> = {};
      Object.entries(state.messages).forEach(([sessionId, messages]) => {
        if (sessionIds.has(sessionId)) {
          cleanedMessages[sessionId] = messages;
        }
      });
      return { ...state, messages: cleanedMessages };
    },
  });

  // Check: Invalid knowledge base selections
  manager.register({
    name: "knowledgeBaseSelections",
    check: (state) => {
      const issues: ConsistencyIssue[] = [];
      const selectedIds = state.knowledgeBase?.selectedDatasetIds;
      if (selectedIds && !Array.isArray(selectedIds)) {
        issues.push({
          type: "invalid_value",
          description: "Knowledge base selectedDatasetIds is not an array",
          path: "knowledgeBase.selectedDatasetIds",
          suggestion: "Reset to empty array",
          autoFixable: true,
        });
      }
      return issues;
    },
    fix: (state) => ({
      ...state,
      knowledgeBase: {
        ...state.knowledgeBase,
        selectedDatasetIds: Array.isArray(state.knowledgeBase?.selectedDatasetIds)
          ? state.knowledgeBase.selectedDatasetIds
          : [],
      },
    }),
  });

  // Check: Message count limits
  manager.register({
    name: "messageCountLimits",
    check: (state) => {
      const MAX_MESSAGES = 100;
      const issues: ConsistencyIssue[] = [];
      if (state.messages) {
        Object.entries(state.messages).forEach(([sessionId, messages]) => {
          if (Array.isArray(messages) && messages.length > MAX_MESSAGES) {
            issues.push({
              type: "stale_data",
              description: `Session "${sessionId}" has ${messages.length} messages (limit: ${MAX_MESSAGES})`,
              path: `messages.${sessionId}`,
              suggestion: "Trim to limit",
              autoFixable: true,
            });
          }
        });
      }
      return issues;
    },
    fix: (state) => {
      const MAX_MESSAGES = 100;
      if (!state.messages) return state;
      const trimmedMessages: Record<string, unknown[]> = {};
      Object.entries(state.messages).forEach(([sessionId, messages]) => {
        if (Array.isArray(messages) && messages.length > MAX_MESSAGES) {
          trimmedMessages[sessionId] = messages.slice(-MAX_MESSAGES);
        } else {
          trimmedMessages[sessionId] = messages;
        }
      });
      return { ...state, messages: trimmedMessages };
    },
  });

  return manager;
}

// ============================================
// Periodic Consistency Check
// ============================================

export interface PeriodicCheckOptions {
  /** Check interval in milliseconds (default: 5 minutes) */
  interval?: number;
  /** Whether to auto-fix issues (default: true) */
  autoFix?: boolean;
  /** Callback on check completion */
  onCheckComplete?: (result: ConsistencyCheckResult) => void;
  /** Callback on fix applied */
  onFixApplied?: (fixedCount: number) => void;
}

/**
 * Create periodic consistency checker
 */
export function createPeriodicConsistencyCheck<T>(
  checker: StateConsistencyManager<T>,
  getState: () => T,
  setState: (state: T) => void,
  options: PeriodicCheckOptions = {}
): { start: () => void; stop: () => void; checkNow: () => ConsistencyCheckResult } {
  const {
    interval = 5 * 60 * 1000, // 5 minutes
    autoFix = true,
    onCheckComplete,
    onFixApplied,
  } = options;

  let intervalId: ReturnType<typeof setInterval> | null = null;

  const checkNow = (): ConsistencyCheckResult => {
    const state = getState();
    const result = checker.check(state);

    onCheckComplete?.(result);

    if (!result.isConsistent && autoFix) {
      const { state: fixedState, fixedCount } = checker.fix(state);
      if (fixedCount > 0) {
        setState(fixedState);
        onFixApplied?.(fixedCount);
      }
    }

    return result;
  };

  const start = () => {
    if (intervalId) return;
    intervalId = setInterval(checkNow, interval);
    // Run initial check
    checkNow();
  };

  const stop = () => {
    if (intervalId) {
      clearInterval(intervalId);
      intervalId = null;
    }
  };

  return { start, stop, checkNow };
}

export default StateVersioningManager;
