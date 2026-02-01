/**
 * HumanInterventionModal - Modal for handling human intervention requests
 *
 * Features:
 * - Focus trap for accessibility
 * - Keyboard navigation
 * - Urgency indicators
 * - Timeout countdown
 */

import React, { useEffect, useRef, useCallback } from 'react';
import { useAgentStore, selectIntervention, selectIsWaitingHuman } from '@/stores/agentStore';
import { HumanConfirmation, type ConfirmationOption } from '@/components/GenerativeUI/HumanConfirmation';

// ============================================
// Types
// ============================================

export interface HumanInterventionModalProps {
  /** Callback when intervention is resolved */
  onResolve: (optionId: string, comment?: string) => void;
  /** Callback when modal is dismissed (if allowed) */
  onDismiss?: () => void;
  /** Whether dismissing is allowed */
  allowDismiss?: boolean;
  /** Default timeout in seconds */
  defaultTimeout?: number;
}

// ============================================
// Helper Functions
// ============================================

function mapOptionsToConfirmation(options: string[]): ConfirmationOption[] {
  return options.map((option, index) => ({
    id: option,
    label: option,
    // Mark first option as recommended if it looks like an affirmative action
    isRecommended: index === 0 && isAffirmativeOption(option),
    // Mark destructive options
    isDestructive: isDestructiveOption(option),
  }));
}

function isAffirmativeOption(option: string): boolean {
  const affirmatives = ['approve', 'confirm', 'proceed', 'continue', 'accept', 'yes', 'ok'];
  const lowerOption = option.toLowerCase();
  return affirmatives.some((a) => lowerOption.includes(a));
}

function isDestructiveOption(option: string): boolean {
  const destructives = ['delete', 'remove', 'cancel', 'reject', 'abort', 'stop', 'terminate'];
  const lowerOption = option.toLowerCase();
  return destructives.some((d) => lowerOption.includes(d));
}

function determineUrgency(reason: string): 'low' | 'medium' | 'high' | 'critical' {
  const lowerReason = reason.toLowerCase();

  // Critical: Contains critical keywords
  if (
    lowerReason.includes('critical') ||
    lowerReason.includes('emergency') ||
    lowerReason.includes('urgent')
  ) {
    return 'critical';
  }

  // High: Contains safety or failure keywords
  if (
    lowerReason.includes('safety') ||
    lowerReason.includes('failure') ||
    lowerReason.includes('error') ||
    lowerReason.includes('security')
  ) {
    return 'high';
  }

  // Medium: Contains important operation keywords
  if (
    lowerReason.includes('confirm') ||
    lowerReason.includes('approve') ||
    lowerReason.includes('decision')
  ) {
    return 'medium';
  }

  return 'low';
}

// ============================================
// Main Component
// ============================================

export function HumanInterventionModal({
  onResolve,
  onDismiss,
  allowDismiss = false,
  defaultTimeout = 300,
}: HumanInterventionModalProps) {
  const modalRef = useRef<HTMLDivElement>(null);
  const previousActiveElement = useRef<HTMLElement | null>(null);

  const intervention = useAgentStore(selectIntervention);
  const isWaitingHuman = useAgentStore(selectIsWaitingHuman);

  // Store previously focused element and focus modal
  useEffect(() => {
    if (intervention && isWaitingHuman) {
      previousActiveElement.current = document.activeElement as HTMLElement;
      modalRef.current?.focus();
    }
  }, [intervention, isWaitingHuman]);

  // Restore focus when modal closes
  useEffect(() => {
    if (!intervention || !isWaitingHuman) {
      previousActiveElement.current?.focus();
    }
  }, [intervention, isWaitingHuman]);

  // Handle escape key
  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      if (e.key === 'Escape' && allowDismiss && onDismiss) {
        onDismiss();
      }
    },
    [allowDismiss, onDismiss]
  );

  useEffect(() => {
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [handleKeyDown]);

  // Prevent body scroll when modal is open
  useEffect(() => {
    if (intervention && isWaitingHuman) {
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = '';
    }
    return () => {
      document.body.style.overflow = '';
    };
  }, [intervention, isWaitingHuman]);

  // Don't render if no intervention
  if (!intervention || !isWaitingHuman) {
    return null;
  }

  const options = mapOptionsToConfirmation(intervention.options);
  const urgency = determineUrgency(intervention.reason);
  const timeout = intervention.timeout || defaultTimeout;

  return (
    <div
      ref={modalRef}
      tabIndex={-1}
      className="focus:outline-none"
      aria-label="Human intervention required"
    >
      <HumanConfirmation
        id={intervention.id}
        title={intervention.reason}
        options={options}
        urgency={urgency}
        timeout={timeout}
        context={intervention.context}
        onSelect={onResolve}
        onDismiss={allowDismiss ? onDismiss : undefined}
        onTimeout={() => {
          // Handle timeout - could auto-dismiss or take default action
          console.warn(`Intervention ${intervention.id} timed out`);
        }}
        isOpen={true}
      />
    </div>
  );
}

export default HumanInterventionModal;
