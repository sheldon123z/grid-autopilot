/**
 * useAgentModePreference Hook - Persisted Agent Mode Preference
 *
 * Manages agent mode preference with localStorage persistence.
 * Provides automatic sync with storage events across tabs.
 */

import { useState, useCallback, useEffect } from 'react';

const STORAGE_KEY = 'grid-autopilot:agent-mode-preference';

export interface AgentModePreference {
  enabled: boolean;
  lastUsed: string;
  settings?: {
    autoConnect?: boolean;
    wsUrl?: string;
  };
}

export interface UseAgentModePreferenceOptions {
  /** Default value when no preference is stored */
  defaultEnabled?: boolean;
  /** Whether to sync preference across browser tabs */
  syncAcrossTabs?: boolean;
}

export interface UseAgentModePreferenceReturn {
  /** Current agent mode state */
  agentMode: boolean;
  /** Toggle agent mode on/off */
  toggleAgentMode: (enabled?: boolean) => void;
  /** Full preference object including settings */
  preference: AgentModePreference;
  /** Update preference settings */
  updateSettings: (settings: Partial<AgentModePreference['settings']>) => void;
  /** Clear stored preference */
  clearPreference: () => void;
}

/**
 * Hook for managing agent mode preference with localStorage persistence.
 *
 * @example
 * ```tsx
 * const { agentMode, toggleAgentMode } = useAgentModePreference();
 *
 * return (
 *   <AgentModeWrapper
 *     agentMode={agentMode}
 *     onToggleAgentMode={toggleAgentMode}
 *   >
 *     <ChatContent />
 *   </AgentModeWrapper>
 * );
 * ```
 */
export function useAgentModePreference(
  options: UseAgentModePreferenceOptions = {}
): UseAgentModePreferenceReturn {
  const { defaultEnabled = false, syncAcrossTabs = true } = options;

  // Load initial preference from localStorage
  const loadPreference = useCallback((): AgentModePreference => {
    try {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (stored) {
        return JSON.parse(stored);
      }
    } catch (e) {
      console.warn('Failed to load agent mode preference:', e);
    }
    return {
      enabled: defaultEnabled,
      lastUsed: new Date().toISOString(),
    };
  }, [defaultEnabled]);

  // Save preference to localStorage
  const savePreference = useCallback((pref: AgentModePreference) => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(pref));
    } catch (e) {
      console.warn('Failed to save agent mode preference:', e);
    }
  }, []);

  const [preference, setPreference] = useState<AgentModePreference>(loadPreference);

  // Toggle agent mode
  const toggleAgentMode = useCallback(
    (enabled?: boolean) => {
      setPreference((prev) => {
        const newPref: AgentModePreference = {
          ...prev,
          enabled: enabled ?? !prev.enabled,
          lastUsed: new Date().toISOString(),
        };
        savePreference(newPref);
        return newPref;
      });
    },
    [savePreference]
  );

  // Update settings
  const updateSettings = useCallback(
    (settings: Partial<AgentModePreference['settings']>) => {
      setPreference((prev) => {
        const newPref: AgentModePreference = {
          ...prev,
          settings: {
            ...prev.settings,
            ...settings,
          },
        };
        savePreference(newPref);
        return newPref;
      });
    },
    [savePreference]
  );

  // Clear preference
  const clearPreference = useCallback(() => {
    try {
      localStorage.removeItem(STORAGE_KEY);
    } catch (e) {
      console.warn('Failed to clear agent mode preference:', e);
    }
    setPreference({
      enabled: defaultEnabled,
      lastUsed: new Date().toISOString(),
    });
  }, [defaultEnabled]);

  // Sync across tabs
  useEffect(() => {
    if (!syncAcrossTabs) return;

    const handleStorageChange = (e: StorageEvent) => {
      if (e.key === STORAGE_KEY && e.newValue) {
        try {
          const newPref = JSON.parse(e.newValue);
          setPreference(newPref);
        } catch {
          // Ignore parse errors
        }
      }
    };

    window.addEventListener('storage', handleStorageChange);
    return () => window.removeEventListener('storage', handleStorageChange);
  }, [syncAcrossTabs]);

  return {
    agentMode: preference.enabled,
    toggleAgentMode,
    preference,
    updateSettings,
    clearPreference,
  };
}

export default useAgentModePreference;
