/**
 * Storage Utilities Index
 *
 * 存储相关工具导出
 */

export {
  createIDBStorage,
  createHybridStorage,
  isIDBAvailable,
  getStorageUsage,
  clearAllData,
  type IDBStorageOptions,
} from "./idbStorage";

export {
  StateVersioningManager,
  StateConsistencyManager,
  createChatStoreVersioning,
  createChatStoreConsistencyChecker,
  createPeriodicConsistencyCheck,
  chatStoreMigrations,
  CHAT_STORE_VERSION,
  type StateVersion,
  type Migration,
  type VersionedState,
  type VersioningOptions,
  type ConsistencyCheckResult,
  type ConsistencyIssue,
  type ConsistencyChecker,
  type PeriodicCheckOptions,
  type ChatStoreState,
} from "./stateVersioning";
