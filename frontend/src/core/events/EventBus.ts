// ============================================
// Event Bus - Pub/Sub Pattern
// ============================================

export type EventHandler<T = any> = (payload: T) => void;

export interface Event<T = any> {
  topic: string;
  payload: T;
  timestamp: number;
}

export class EventBus {
  private handlers: Map<string, Set<EventHandler>> = new Map();
  private history: Event[] = [];
  private maxHistory: number;
  private debug: boolean;

  constructor(options: { maxHistory?: number; debug?: boolean } = {}) {
    this.maxHistory = options.maxHistory ?? 100;
    this.debug = options.debug ?? false;
  }

  /**
   * Publish an event to all subscribers
   */
  publish<T = any>(topic: string, payload: T): void {
    const event: Event<T> = {
      topic,
      payload,
      timestamp: Date.now(),
    };

    // Store in history
    this.history.push(event);
    if (this.history.length > this.maxHistory) {
      this.history.shift();
    }

    // Log if debug enabled
    if (this.debug) {
      console.log(`[EventBus] Published: ${topic}`, payload);
    }

    // Notify handlers
    const handlers = this.handlers.get(topic);
    if (handlers && handlers.size > 0) {
      handlers.forEach((handler) => {
        try {
          handler(payload);
        } catch (error) {
          console.error(`[EventBus] Handler error for topic "${topic}":`, error);
        }
      });
    } else if (this.debug) {
      console.warn(`[EventBus] No handlers for topic: ${topic}`);
    }

    // Notify wildcard handlers
    const wildcardHandlers = this.handlers.get("*");
    if (wildcardHandlers) {
      wildcardHandlers.forEach((handler) => {
        try {
          handler({ topic, payload });
        } catch (error) {
          console.error("[EventBus] Wildcard handler error:", error);
        }
      });
    }
  }

  /**
   * Subscribe to a topic
   * Returns an unsubscribe function
   */
  subscribe<T = any>(topic: string, handler: EventHandler<T>): () => void {
    if (!this.handlers.has(topic)) {
      this.handlers.set(topic, new Set());
    }
    this.handlers.get(topic)!.add(handler);

    if (this.debug) {
      console.log(`[EventBus] Subscribed to: ${topic}`);
    }

    // Return unsubscribe function
    return () => {
      const handlers = this.handlers.get(topic);
      if (handlers) {
        handlers.delete(handler);
        if (handlers.size === 0) {
          this.handlers.delete(topic);
        }
        if (this.debug) {
          console.log(`[EventBus] Unsubscribed from: ${topic}`);
        }
      }
    };
  }

  /**
   * Subscribe to all events (wildcard subscription)
   */
  subscribeAll(handler: EventHandler<{ topic: string; payload: any }>): () => void {
    return this.subscribe("*", handler);
  }

  /**
   * Unsubscribe all handlers for a topic
   */
  unsubscribeAll(topic: string): void {
    this.handlers.delete(topic);
    if (this.debug) {
      console.log(`[EventBus] Unsubscribed all handlers from: ${topic}`);
    }
  }

  /**
   * Get event history
   */
  getHistory(topic?: string): Event[] {
    if (topic) {
      return this.history.filter((event) => event.topic === topic);
    }
    return [...this.history];
  }

  /**
   * Get recent events (last N)
   */
  getRecent(count: number): Event[] {
    return this.history.slice(-count);
  }

  /**
   * Get event history within time range
   */
  getHistoryInRange(startTime: number, endTime: number): Event[] {
    return this.history.filter(
      (event) => event.timestamp >= startTime && event.timestamp <= endTime
    );
  }

  /**
   * Clear all handlers
   */
  clear(): void {
    this.handlers.clear();
    if (this.debug) {
      console.log("[EventBus] Cleared all handlers");
    }
  }

  /**
   * Clear event history
   */
  clearHistory(): void {
    this.history = [];
    if (this.debug) {
      console.log("[EventBus] Cleared event history");
    }
  }

  /**
   * Get statistics
   */
  getStats(): {
    topics: number;
    handlers: number;
    historySize: number;
    topicList: string[];
  } {
    let totalHandlers = 0;
    this.handlers.forEach((handlers) => {
      totalHandlers += handlers.size;
    });

    return {
      topics: this.handlers.size,
      handlers: totalHandlers,
      historySize: this.history.length,
      topicList: Array.from(this.handlers.keys()),
    };
  }

  /**
   * Enable/disable debug mode
   */
  setDebug(enabled: boolean): void {
    this.debug = enabled;
  }
}

// Create global event bus instance
export const eventBus = new EventBus({ debug: false });
