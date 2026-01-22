import { CardPlugin, CardCategory } from "./types";

/**
 * Card Plugin Registry
 * Manages registration and lookup of card plugins
 */
export class CardPluginRegistry {
  private plugins: Map<string, CardPlugin> = new Map();

  /**
   * Register a single card plugin
   */
  register(plugin: CardPlugin): void {
    if (this.plugins.has(plugin.id)) {
      console.warn(
        `[CardPluginRegistry] Plugin with id "${plugin.id}" is already registered. Overwriting...`
      );
    }

    this.plugins.set(plugin.id, plugin);
  }

  /**
   * Register multiple card plugins at once
   */
  registerAll(plugins: CardPlugin[]): void {
    plugins.forEach((plugin) => this.register(plugin));
  }

  /**
   * Get a card plugin by its ID
   */
  get(cardType: string): CardPlugin | undefined {
    return this.plugins.get(cardType);
  }

  /**
   * Get all plugins in a specific category
   */
  getByCategory(category: CardCategory): CardPlugin[] {
    return Array.from(this.plugins.values()).filter(
      (plugin) => plugin.category === category
    );
  }

  /**
   * Get all registered plugins
   */
  getAll(): CardPlugin[] {
    return Array.from(this.plugins.values());
  }

  /**
   * Check if a plugin is registered
   */
  has(cardType: string): boolean {
    return this.plugins.has(cardType);
  }

  /**
   * Unregister a plugin
   */
  unregister(cardType: string): boolean {
    return this.plugins.delete(cardType);
  }

  /**
   * Clear all registered plugins
   */
  clear(): void {
    this.plugins.clear();
  }

  /**
   * Get registry statistics
   */
  getStats(): {
    total: number;
    byMode: Record<string, number>;
    byCategory: Record<string, number>;
  } {
    const plugins = this.getAll();
    return {
      total: plugins.length,
      byMode: plugins.reduce(
        (acc, p) => {
          acc[p.mode] = (acc[p.mode] || 0) + 1;
          return acc;
        },
        {} as Record<string, number>
      ),
      byCategory: plugins.reduce(
        (acc, p) => {
          acc[p.category] = (acc[p.category] || 0) + 1;
          return acc;
        },
        {} as Record<string, number>
      ),
    };
  }
}

/**
 * Singleton instance of the card plugin registry
 */
export const cardPluginRegistry = new CardPluginRegistry();
