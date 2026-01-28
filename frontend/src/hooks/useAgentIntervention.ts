/**
 * useAgentIntervention Hook - Human Intervention Management
 *
 * Manages human intervention requests from the agent system.
 * Tracks intervention state, timeout, and response submission.
 */

import { useCallback, useEffect, useRef, useState } from 'react';
import { useAgentStore } from '@/stores/agentStore';

export interface InterventionData {
  id: string;
  reason: string;
  options: string[];
  context?: Record<string, unknown>;
  timeout?: number; // Timeout in seconds
}

export interface UseAgentInterventionOptions {
  /** Default timeout in seconds (default: 300 = 5 minutes) */
  defaultTimeout?: number;
  /** Callback when timeout is reached */
  onTimeout?: (interventionId: string) => void;
}

export interface UseAgentInterventionReturn {
  /** Current intervention (if any) */
  intervention: InterventionData | null;
  /** Whether there's a pending intervention */
  hasPendingIntervention: boolean;
  /** Remaining time in seconds (if timeout set) */
  remainingTime: number | null;
  /** Whether the intervention has timed out */
  isTimedOut: boolean;
  /** Submit a response to the intervention */
  submitResponse: (option: string, comment?: string) => Promise<void>;
  /** Dismiss the intervention without response (if allowed) */
  dismiss: () => void;
  /** Reset intervention state */
  reset: () => void;
}

const DEFAULT_TIMEOUT = 300; // 5 minutes

/**
 * Hook for managing agent intervention requests.
 *
 * @example
 * ```tsx
 * const {
 *   intervention,
 *   hasPendingIntervention,
 *   remainingTime,
 *   submitResponse,
 * } = useAgentIntervention({
 *   onTimeout: (id) => console.log('Intervention timed out:', id),
 * });
 *
 * if (hasPendingIntervention && intervention) {
 *   return (
 *     <InterventionDialog
 *       title={intervention.reason}
 *       options={intervention.options}
 *       remainingTime={remainingTime}
 *       onSelect={(option, comment) => submitResponse(option, comment)}
 *     />
 *   );
 * }
 * ```
 */
export function useAgentIntervention(
  options: UseAgentInterventionOptions = {}
): UseAgentInterventionReturn {
  const { defaultTimeout = DEFAULT_TIMEOUT, onTimeout } = options;

  const { intervention, clearIntervention } = useAgentStore();

  const [remainingTime, setRemainingTime] = useState<number | null>(null);
  const [isTimedOut, setIsTimedOut] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const timerRef = useRef<number | null>(null);
  const startTimeRef = useRef<number | null>(null);

  // Get the intervention data
  const interventionData: InterventionData | null = intervention
    ? {
        id: intervention.id,
        reason: intervention.reason,
        options: intervention.options,
        context: intervention.context,
        timeout: intervention.timeout ?? defaultTimeout,
      }
    : null;

  // Start countdown timer
  const startTimer = useCallback((timeout: number) => {
    // Clear any existing timer
    if (timerRef.current) {
      clearInterval(timerRef.current);
    }

    startTimeRef.current = Date.now();
    setRemainingTime(timeout);
    setIsTimedOut(false);

    timerRef.current = window.setInterval(() => {
      const elapsed = Math.floor((Date.now() - (startTimeRef.current ?? 0)) / 1000);
      const remaining = timeout - elapsed;

      if (remaining <= 0) {
        setRemainingTime(0);
        setIsTimedOut(true);
        if (timerRef.current) {
          clearInterval(timerRef.current);
          timerRef.current = null;
        }
        if (interventionData && onTimeout) {
          onTimeout(interventionData.id);
        }
      } else {
        setRemainingTime(remaining);
      }
    }, 1000);
  }, [onTimeout, interventionData]);

  // Stop countdown timer
  const stopTimer = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    startTimeRef.current = null;
    setRemainingTime(null);
  }, []);

  // Submit response to intervention
  const submitResponse = useCallback(async (option: string, comment?: string) => {
    if (!interventionData || isSubmitting) {
      return;
    }

    setIsSubmitting(true);

    try {
      const response = await fetch(
        `/api/v1/agent/intervention/${interventionData.id}/resolve`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            intervention_id: interventionData.id,
            selected_option: option,
            comment,
          }),
        }
      );

      if (!response.ok) {
        throw new Error('Failed to submit intervention response');
      }

      // Clear the intervention
      stopTimer();
      clearIntervention();
    } catch (error) {
      console.error('Error submitting intervention response:', error);
      throw error;
    } finally {
      setIsSubmitting(false);
    }
  }, [interventionData, isSubmitting, stopTimer, clearIntervention]);

  // Dismiss intervention without response
  const dismiss = useCallback(() => {
    stopTimer();
    clearIntervention();
    setIsTimedOut(false);
  }, [stopTimer, clearIntervention]);

  // Reset state
  const reset = useCallback(() => {
    stopTimer();
    clearIntervention();
    setIsTimedOut(false);
    setIsSubmitting(false);
  }, [stopTimer, clearIntervention]);

  // Start timer when intervention arrives
  useEffect(() => {
    if (interventionData) {
      const timeout = interventionData.timeout ?? defaultTimeout;
      startTimer(timeout);
    } else {
      stopTimer();
      setIsTimedOut(false);
    }

    return () => {
      stopTimer();
    };
  }, [interventionData?.id, defaultTimeout, startTimer, stopTimer]);

  return {
    intervention: interventionData,
    hasPendingIntervention: interventionData !== null,
    remainingTime,
    isTimedOut,
    submitResponse,
    dismiss,
    reset,
  };
}

export default useAgentIntervention;
