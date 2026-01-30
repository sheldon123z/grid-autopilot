/**
 * idbStorage - IndexedDB Storage Adapter for Zustand Persist
 *
 * 提供 IndexedDB 存储支持，用于大数据持久化（消息历史等）。
 * 相比 localStorage，IndexedDB 支持更大的存储容量和异步操作。
 */

// ============================================
// Types
// ============================================

export interface IDBStorageOptions {
  /** Database name */
  dbName?: string;
  /** Store name */
  storeName?: string;
  /** Database version */
  version?: number;
}

// ============================================
// IndexedDB Helper Functions
// ============================================

const DEFAULT_DB_NAME = "grid-autopilot-storage";
const DEFAULT_STORE_NAME = "zustand-persist";
const DEFAULT_VERSION = 1;

let dbPromise: Promise<IDBDatabase> | null = null;

function openDB(options: IDBStorageOptions = {}): Promise<IDBDatabase> {
  const {
    dbName = DEFAULT_DB_NAME,
    storeName = DEFAULT_STORE_NAME,
    version = DEFAULT_VERSION,
  } = options;

  if (dbPromise) {
    return dbPromise;
  }

  dbPromise = new Promise<IDBDatabase>((resolve, reject) => {
    if (typeof indexedDB === "undefined") {
      reject(new Error("IndexedDB not supported"));
      return;
    }

    const request = indexedDB.open(dbName, version);

    request.onerror = () => {
      dbPromise = null;
      reject(request.error);
    };

    request.onsuccess = () => {
      resolve(request.result);
    };

    request.onupgradeneeded = (event) => {
      const db = (event.target as IDBOpenDBRequest).result;
      if (!db.objectStoreNames.contains(storeName)) {
        db.createObjectStore(storeName);
      }
    };
  });

  return dbPromise;
}

async function getValue<T>(key: string, options: IDBStorageOptions = {}): Promise<T | null> {
  const { storeName = DEFAULT_STORE_NAME } = options;

  try {
    const db = await openDB(options);
    return new Promise<T | null>((resolve, reject) => {
      const transaction = db.transaction(storeName, "readonly");
      const store = transaction.objectStore(storeName);
      const request = store.get(key);

      request.onerror = () => reject(request.error);
      request.onsuccess = () => resolve(request.result ?? null);
    });
  } catch (error) {
    console.warn("[idbStorage] getValue failed:", error);
    return null;
  }
}

async function setValue<T>(key: string, value: T, options: IDBStorageOptions = {}): Promise<void> {
  const { storeName = DEFAULT_STORE_NAME } = options;

  try {
    const db = await openDB(options);
    return new Promise<void>((resolve, reject) => {
      const transaction = db.transaction(storeName, "readwrite");
      const store = transaction.objectStore(storeName);
      const request = store.put(value, key);

      request.onerror = () => reject(request.error);
      request.onsuccess = () => resolve();
    });
  } catch (error) {
    console.warn("[idbStorage] setValue failed:", error);
  }
}

async function deleteValue(key: string, options: IDBStorageOptions = {}): Promise<void> {
  const { storeName = DEFAULT_STORE_NAME } = options;

  try {
    const db = await openDB(options);
    return new Promise<void>((resolve, reject) => {
      const transaction = db.transaction(storeName, "readwrite");
      const store = transaction.objectStore(storeName);
      const request = store.delete(key);

      request.onerror = () => reject(request.error);
      request.onsuccess = () => resolve();
    });
  } catch (error) {
    console.warn("[idbStorage] deleteValue failed:", error);
  }
}

async function clearStore(options: IDBStorageOptions = {}): Promise<void> {
  const { storeName = DEFAULT_STORE_NAME } = options;

  try {
    const db = await openDB(options);
    return new Promise<void>((resolve, reject) => {
      const transaction = db.transaction(storeName, "readwrite");
      const store = transaction.objectStore(storeName);
      const request = store.clear();

      request.onerror = () => reject(request.error);
      request.onsuccess = () => resolve();
    });
  } catch (error) {
    console.warn("[idbStorage] clearStore failed:", error);
  }
}

// ============================================
// Zustand Storage Adapter
// ============================================

/**
 * Create an IndexedDB storage adapter for Zustand persist middleware
 *
 * @example
 * ```ts
 * import { createIDBStorage } from './utils/storage/idbStorage';
 *
 * const useStore = create(
 *   persist(
 *     (set, get) => ({ ... }),
 *     {
 *       name: 'my-store',
 *       storage: createIDBStorage(),
 *     }
 *   )
 * );
 * ```
 */
export function createIDBStorage(options: IDBStorageOptions = {}) {
  return {
    getItem: async (name: string): Promise<string | null> => {
      const value = await getValue<string>(name, options);
      return value;
    },

    setItem: async (name: string, value: string): Promise<void> => {
      await setValue(name, value, options);
    },

    removeItem: async (name: string): Promise<void> => {
      await deleteValue(name, options);
    },
  };
}

// ============================================
// Hybrid Storage (localStorage + IndexedDB)
// ============================================

/**
 * Create a hybrid storage that uses localStorage for small data
 * and IndexedDB for large data (messages, etc.)
 *
 * @param sizeThreshold - Size in bytes above which to use IndexedDB (default: 10KB)
 */
export function createHybridStorage(
  sizeThreshold = 10 * 1024,
  idbOptions: IDBStorageOptions = {}
) {
  const idbStorage = createIDBStorage(idbOptions);

  return {
    getItem: async (name: string): Promise<string | null> => {
      // Try localStorage first (faster for small data)
      try {
        const localValue = localStorage.getItem(name);
        if (localValue !== null) {
          return localValue;
        }
      } catch {
        // localStorage might be unavailable
      }

      // Fall back to IndexedDB
      return idbStorage.getItem(name);
    },

    setItem: async (name: string, value: string): Promise<void> => {
      const size = new Blob([value]).size;

      if (size < sizeThreshold) {
        // Use localStorage for small data
        try {
          localStorage.setItem(name, value);
          // Remove from IndexedDB if it exists there
          await idbStorage.removeItem(name);
          return;
        } catch {
          // localStorage full or unavailable, fall through to IndexedDB
        }
      }

      // Use IndexedDB for large data
      await idbStorage.setItem(name, value);
      // Remove from localStorage if it exists there
      try {
        localStorage.removeItem(name);
      } catch {
        // Ignore
      }
    },

    removeItem: async (name: string): Promise<void> => {
      try {
        localStorage.removeItem(name);
      } catch {
        // Ignore
      }
      await idbStorage.removeItem(name);
    },
  };
}

// ============================================
// Utility Functions
// ============================================

/**
 * Check if IndexedDB is available
 */
export function isIDBAvailable(): boolean {
  try {
    return typeof indexedDB !== "undefined";
  } catch {
    return false;
  }
}

/**
 * Get approximate storage usage for IndexedDB
 */
export async function getStorageUsage(): Promise<{
  usage: number;
  quota: number;
  percentUsed: number;
} | null> {
  if (typeof navigator === "undefined" || !navigator.storage?.estimate) {
    return null;
  }

  try {
    const estimate = await navigator.storage.estimate();
    const usage = estimate.usage || 0;
    const quota = estimate.quota || 0;
    return {
      usage,
      quota,
      percentUsed: quota > 0 ? (usage / quota) * 100 : 0,
    };
  } catch {
    return null;
  }
}

/**
 * Clear all IndexedDB data for this app
 */
export async function clearAllData(options: IDBStorageOptions = {}): Promise<void> {
  await clearStore(options);
}

export default createIDBStorage;
