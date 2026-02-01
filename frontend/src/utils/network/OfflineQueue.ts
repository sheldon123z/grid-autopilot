/**
 * OfflineQueue - 离线消息队列
 *
 * 使用 IndexedDB 存储离线时的消息，网络恢复后自动重发。
 */

// ============================================
// Types
// ============================================

export interface QueuedMessage {
  id: string;
  type: "chat" | "action" | "sync";
  payload: unknown;
  createdAt: number;
  retryCount: number;
  maxRetries: number;
  priority: number;
  sessionId?: string;
}

export interface OfflineQueueOptions {
  /** Database name (default: "grid-offline-queue") */
  dbName?: string;
  /** Store name (default: "messages") */
  storeName?: string;
  /** Maximum queue size (default: 1000) */
  maxSize?: number;
  /** Default max retries (default: 3) */
  defaultMaxRetries?: number;
  /** Message TTL in ms (default: 24 hours) */
  messageTTL?: number;
  /** Process interval in ms (default: 5000) */
  processInterval?: number;
}

export interface OfflineQueueEvents {
  onProcess?: (message: QueuedMessage) => Promise<boolean>;
  onProcessSuccess?: (message: QueuedMessage) => void;
  onProcessFailure?: (message: QueuedMessage, error: Error) => void;
  onQueueChange?: (count: number) => void;
}

// ============================================
// Constants
// ============================================

const DEFAULT_OPTIONS: Required<OfflineQueueOptions> = {
  dbName: "grid-offline-queue",
  storeName: "messages",
  maxSize: 1000,
  defaultMaxRetries: 3,
  messageTTL: 24 * 60 * 60 * 1000, // 24 hours
  processInterval: 5000,
};

// ============================================
// IndexedDB Helpers
// ============================================

function openDatabase(dbName: string, storeName: string): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(dbName, 1);

    request.onerror = () => {
      reject(new Error(`Failed to open database: ${request.error?.message}`));
    };

    request.onsuccess = () => {
      resolve(request.result);
    };

    request.onupgradeneeded = (event) => {
      const db = (event.target as IDBOpenDBRequest).result;
      if (!db.objectStoreNames.contains(storeName)) {
        const store = db.createObjectStore(storeName, { keyPath: "id" });
        store.createIndex("createdAt", "createdAt", { unique: false });
        store.createIndex("priority", "priority", { unique: false });
        store.createIndex("type", "type", { unique: false });
      }
    };
  });
}

// ============================================
// Main Class
// ============================================

export class OfflineQueue {
  private options: Required<OfflineQueueOptions>;
  private events: OfflineQueueEvents = {};
  private db: IDBDatabase | null = null;
  private isProcessing = false;
  private processTimer: ReturnType<typeof setInterval> | null = null;
  private isOnline = true;

  // Event listener references for cleanup
  private onlineHandler: (() => void) | null = null;
  private offlineHandler: (() => void) | null = null;

  constructor(options?: OfflineQueueOptions, events?: OfflineQueueEvents) {
    this.options = { ...DEFAULT_OPTIONS, ...options };
    this.events = events || {};
    this.isOnline = typeof navigator !== "undefined" ? navigator.onLine : true;

    this.init();
  }

  // ============================================
  // Initialization
  // ============================================

  private async init(): Promise<void> {
    try {
      this.db = await openDatabase(this.options.dbName, this.options.storeName);
      await this.cleanupExpiredMessages();
      this.setupNetworkListeners();
      this.startProcessing();
    } catch (error) {
      console.error("[OfflineQueue] Initialization failed:", error);
    }
  }

  private setupNetworkListeners(): void {
    if (typeof window === "undefined") return;

    this.onlineHandler = () => {
      this.isOnline = true;
      this.processQueue();
    };
    window.addEventListener("online", this.onlineHandler);

    this.offlineHandler = () => {
      this.isOnline = false;
    };
    window.addEventListener("offline", this.offlineHandler);
  }

  private removeNetworkListeners(): void {
    if (typeof window === "undefined") return;

    if (this.onlineHandler) {
      window.removeEventListener("online", this.onlineHandler);
      this.onlineHandler = null;
    }
    if (this.offlineHandler) {
      window.removeEventListener("offline", this.offlineHandler);
      this.offlineHandler = null;
    }
  }

  // ============================================
  // Public Methods
  // ============================================

  /**
   * Add a message to the queue
   */
  async enqueue(
    type: QueuedMessage["type"],
    payload: unknown,
    options?: {
      priority?: number;
      maxRetries?: number;
      sessionId?: string;
    }
  ): Promise<string> {
    if (!this.db) {
      throw new Error("Database not initialized");
    }

    const message: QueuedMessage = {
      id: this.generateId(),
      type,
      payload,
      createdAt: Date.now(),
      retryCount: 0,
      maxRetries: options?.maxRetries ?? this.options.defaultMaxRetries,
      priority: options?.priority ?? 0,
      sessionId: options?.sessionId,
    };

    await this.addToStore(message);
    await this.enforceMaxSize();
    this.notifyQueueChange();

    // Try immediate processing if online
    if (this.isOnline) {
      this.processQueue();
    }

    return message.id;
  }

  /**
   * Remove a message from the queue
   */
  async dequeue(id: string): Promise<void> {
    if (!this.db) return;

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction(this.options.storeName, "readwrite");
      const store = transaction.objectStore(this.options.storeName);
      const request = store.delete(id);

      request.onsuccess = () => {
        this.notifyQueueChange();
        resolve();
      };
      request.onerror = () => reject(request.error);
    });
  }

  /**
   * Get all queued messages
   */
  async getAll(): Promise<QueuedMessage[]> {
    if (!this.db) return [];

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction(this.options.storeName, "readonly");
      const store = transaction.objectStore(this.options.storeName);
      const request = store.getAll();

      request.onsuccess = () => resolve(request.result || []);
      request.onerror = () => reject(request.error);
    });
  }

  /**
   * Get queue count
   */
  async getCount(): Promise<number> {
    if (!this.db) return 0;

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction(this.options.storeName, "readonly");
      const store = transaction.objectStore(this.options.storeName);
      const request = store.count();

      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
  }

  /**
   * Clear all messages
   */
  async clear(): Promise<void> {
    if (!this.db) return;

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction(this.options.storeName, "readwrite");
      const store = transaction.objectStore(this.options.storeName);
      const request = store.clear();

      request.onsuccess = () => {
        this.notifyQueueChange();
        resolve();
      };
      request.onerror = () => reject(request.error);
    });
  }

  /**
   * Set event handler
   */
  on<K extends keyof OfflineQueueEvents>(event: K, handler: OfflineQueueEvents[K]): void {
    this.events[event] = handler;
  }

  /**
   * Force process queue
   */
  async processQueue(): Promise<void> {
    if (this.isProcessing || !this.isOnline || !this.events.onProcess) {
      return;
    }

    this.isProcessing = true;

    try {
      const messages = await this.getAll();
      // Sort by priority (higher first) then by createdAt (older first)
      messages.sort((a, b) => {
        if (b.priority !== a.priority) return b.priority - a.priority;
        return a.createdAt - b.createdAt;
      });

      for (const message of messages) {
        if (!this.isOnline) break;

        try {
          const success = await this.events.onProcess(message);

          if (success) {
            await this.dequeue(message.id);
            this.events.onProcessSuccess?.(message);
          } else {
            await this.handleRetry(message, new Error("Process returned false"));
          }
        } catch (error) {
          await this.handleRetry(message, error instanceof Error ? error : new Error(String(error)));
        }
      }
    } finally {
      this.isProcessing = false;
    }
  }

  /**
   * Stop queue processing
   */
  stop(): void {
    if (this.processTimer) {
      clearInterval(this.processTimer);
      this.processTimer = null;
    }
  }

  /**
   * Close database connection and cleanup all resources
   */
  close(): void {
    this.stop();
    this.removeNetworkListeners();
    if (this.db) {
      this.db.close();
      this.db = null;
    }
  }

  // ============================================
  // Private Methods
  // ============================================

  private generateId(): string {
    return `${Date.now()}-${Math.random().toString(36).slice(2, 11)}`;
  }

  private async addToStore(message: QueuedMessage): Promise<void> {
    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction(this.options.storeName, "readwrite");
      const store = transaction.objectStore(this.options.storeName);
      const request = store.add(message);

      request.onsuccess = () => resolve();
      request.onerror = () => reject(request.error);
    });
  }

  private async updateMessage(message: QueuedMessage): Promise<void> {
    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction(this.options.storeName, "readwrite");
      const store = transaction.objectStore(this.options.storeName);
      const request = store.put(message);

      request.onsuccess = () => resolve();
      request.onerror = () => reject(request.error);
    });
  }

  private async handleRetry(message: QueuedMessage, error: Error): Promise<void> {
    message.retryCount++;

    if (message.retryCount >= message.maxRetries) {
      // Max retries reached, remove from queue
      await this.dequeue(message.id);
      this.events.onProcessFailure?.(message, error);
    } else {
      // Update retry count
      await this.updateMessage(message);
      this.events.onProcessFailure?.(message, error);
    }
  }

  private async enforceMaxSize(): Promise<void> {
    const count = await this.getCount();
    if (count <= this.options.maxSize) return;

    const messages = await this.getAll();
    // Sort by priority (lower first) and createdAt (older first) to remove low-priority old messages
    messages.sort((a, b) => {
      if (a.priority !== b.priority) return a.priority - b.priority;
      return a.createdAt - b.createdAt;
    });

    const toRemove = messages.slice(0, count - this.options.maxSize);
    for (const msg of toRemove) {
      await this.dequeue(msg.id);
    }
  }

  private async cleanupExpiredMessages(): Promise<void> {
    const messages = await this.getAll();
    const now = Date.now();

    for (const message of messages) {
      if (now - message.createdAt > this.options.messageTTL) {
        await this.dequeue(message.id);
      }
    }
  }

  private startProcessing(): void {
    this.processTimer = setInterval(() => {
      if (this.isOnline) {
        this.processQueue();
      }
    }, this.options.processInterval);
  }

  private async notifyQueueChange(): Promise<void> {
    if (this.events.onQueueChange) {
      const count = await this.getCount();
      this.events.onQueueChange(count);
    }
  }
}

export default OfflineQueue;
