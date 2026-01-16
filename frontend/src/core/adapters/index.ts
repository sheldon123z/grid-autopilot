// ============================================
// Platform Adapters Barrel Export
// ============================================

export { BaseAdapter } from "./BaseAdapter";
export type { AdapterConfig, AdapterOptions } from "./BaseAdapter";

export { GMCPAdapter } from "./GMCPAdapter";
export { ISDPAdapter } from "./ISDPAdapter";
export { FCDSAdapter } from "./FCDSAdapter";

// Create adapter instances
import { httpClient } from "../http";
import { eventBus } from "../events";
import { GMCPAdapter } from "./GMCPAdapter";
import { ISDPAdapter } from "./ISDPAdapter";
import { FCDSAdapter } from "./FCDSAdapter";

const adapterOptions = { httpClient, eventBus };

export const gmcpAdapter = new GMCPAdapter({}, adapterOptions);
export const isdpAdapter = new ISDPAdapter({}, adapterOptions);
export const fcdsAdapter = new FCDSAdapter({}, adapterOptions);

/**
 * Initialize all adapters
 */
export async function initializeAdapters(): Promise<void> {
  console.log("[Adapters] Initializing all platform adapters...");

  await Promise.allSettled([
    gmcpAdapter.initialize(),
    isdpAdapter.initialize(),
    fcdsAdapter.initialize(),
  ]);

  console.log("[Adapters] All adapters initialized");
}

/**
 * Dispose all adapters
 */
export function disposeAdapters(): void {
  console.log("[Adapters] Disposing all platform adapters...");

  gmcpAdapter.dispose();
  isdpAdapter.dispose();
  fcdsAdapter.dispose();

  console.log("[Adapters] All adapters disposed");
}

/**
 * Health check for all adapters
 */
export async function checkAdaptersHealth(): Promise<Record<string, boolean>> {
  const results = await Promise.allSettled([
    gmcpAdapter.healthCheck(),
    isdpAdapter.healthCheck(),
    fcdsAdapter.healthCheck(),
  ]);

  return {
    gmcp: results[0].status === "fulfilled" && results[0].value,
    isdp: results[1].status === "fulfilled" && results[1].value,
    fcds: results[2].status === "fulfilled" && results[2].value,
  };
}
