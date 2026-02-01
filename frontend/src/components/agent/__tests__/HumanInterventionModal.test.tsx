/**
 * Tests for HumanInterventionModal component
 *
 * Tests intervention modal including:
 * - Visibility based on store state
 * - Option mapping
 * - Urgency detection
 * - Keyboard handling (Escape)
 * - Focus management
 * - Body scroll lock
 */

import { render, screen, fireEvent } from '@testing-library/react';
import { vi, describe, it, expect, beforeEach, afterEach } from 'vitest';
import React from 'react';
import { HumanInterventionModal } from '../HumanInterventionModal';
import type { InterventionRequest } from '@/stores/agentStore';

// Mock HumanConfirmation component
vi.mock('@/components/GenerativeUI/HumanConfirmation', () => ({
  HumanConfirmation: ({
    id,
    title,
    options,
    urgency,
    timeout,
    onSelect,
    onDismiss,
    isOpen,
  }: {
    id: string;
    title: string;
    options: Array<{ id: string; label: string; isRecommended?: boolean; isDestructive?: boolean }>;
    urgency: string;
    timeout: number;
    onSelect: (optionId: string, comment?: string) => void;
    onDismiss?: () => void;
    isOpen: boolean;
  }) =>
    isOpen ? (
      <div data-testid="human-confirmation" data-urgency={urgency}>
        <h2>{title}</h2>
        <div data-testid="options">
          {options.map((opt) => (
            <button
              key={opt.id}
              data-testid={`option-${opt.id}`}
              data-recommended={opt.isRecommended}
              data-destructive={opt.isDestructive}
              onClick={() => onSelect(opt.id)}
            >
              {opt.label}
            </button>
          ))}
        </div>
        {onDismiss && (
          <button data-testid="dismiss-button" onClick={onDismiss}>
            Dismiss
          </button>
        )}
        <span data-testid="timeout">{timeout}</span>
        <span data-testid="id">{id}</span>
      </div>
    ) : null,
}));

// Mock store
let mockIntervention: InterventionRequest | null = null;
let mockIsWaitingHuman = false;

vi.mock('@/stores/agentStore', () => ({
  useAgentStore: vi.fn((selector) => {
    const state = {
      intervention: mockIntervention,
      phase: mockIsWaitingHuman ? 'waiting_human' : 'idle',
    };
    if (typeof selector === 'function') {
      return selector(state);
    }
    return state;
  }),
  selectIntervention: (state: { intervention: InterventionRequest | null }) =>
    state.intervention,
  selectIsWaitingHuman: (state: { phase: string }) => state.phase === 'waiting_human',
}));

describe('HumanInterventionModal', () => {
  const mockOnResolve = vi.fn();
  const mockOnDismiss = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
    mockIntervention = null;
    mockIsWaitingHuman = false;
    document.body.style.overflow = '';
  });

  afterEach(() => {
    document.body.style.overflow = '';
  });

  describe('Visibility', () => {
    it('does not render when no intervention', () => {
      mockIntervention = null;
      mockIsWaitingHuman = false;

      const { container } = render(
        <HumanInterventionModal onResolve={mockOnResolve} />
      );

      expect(container.querySelector('[data-testid="human-confirmation"]')).not.toBeInTheDocument();
    });

    it('does not render when not waiting for human', () => {
      mockIntervention = {
        id: 'int-1',
        reason: 'Test reason',
        options: ['approve', 'reject'],
        context: {},
        timeout: 300,
      };
      mockIsWaitingHuman = false;

      const { container } = render(
        <HumanInterventionModal onResolve={mockOnResolve} />
      );

      expect(container.querySelector('[data-testid="human-confirmation"]')).not.toBeInTheDocument();
    });

    it('renders when intervention exists and waiting for human', () => {
      mockIntervention = {
        id: 'int-1',
        reason: 'Test reason',
        options: ['approve', 'reject'],
        context: {},
        timeout: 300,
      };
      mockIsWaitingHuman = true;

      render(<HumanInterventionModal onResolve={mockOnResolve} />);

      expect(screen.getByTestId('human-confirmation')).toBeInTheDocument();
    });
  });

  describe('Option Mapping', () => {
    beforeEach(() => {
      mockIsWaitingHuman = true;
    });

    it('maps options to confirmation options', () => {
      mockIntervention = {
        id: 'int-1',
        reason: 'Test',
        options: ['approve', 'modify', 'reject'],
        context: {},
        timeout: 300,
      };

      render(<HumanInterventionModal onResolve={mockOnResolve} />);

      expect(screen.getByTestId('option-approve')).toBeInTheDocument();
      expect(screen.getByTestId('option-modify')).toBeInTheDocument();
      expect(screen.getByTestId('option-reject')).toBeInTheDocument();
    });

    it('marks affirmative options as recommended', () => {
      mockIntervention = {
        id: 'int-1',
        reason: 'Test',
        options: ['approve', 'reject'],
        context: {},
        timeout: 300,
      };

      render(<HumanInterventionModal onResolve={mockOnResolve} />);

      const approveButton = screen.getByTestId('option-approve');
      expect(approveButton.dataset.recommended).toBe('true');
    });

    it('marks destructive options', () => {
      mockIntervention = {
        id: 'int-1',
        reason: 'Test',
        options: ['approve', 'delete'],
        context: {},
        timeout: 300,
      };

      render(<HumanInterventionModal onResolve={mockOnResolve} />);

      const deleteButton = screen.getByTestId('option-delete');
      expect(deleteButton.dataset.destructive).toBe('true');
    });

    it('calls onResolve when option is selected', () => {
      mockIntervention = {
        id: 'int-1',
        reason: 'Test',
        options: ['approve'],
        context: {},
        timeout: 300,
      };

      render(<HumanInterventionModal onResolve={mockOnResolve} />);

      fireEvent.click(screen.getByTestId('option-approve'));
      expect(mockOnResolve).toHaveBeenCalledWith('approve');
    });
  });

  describe('Urgency Detection', () => {
    beforeEach(() => {
      mockIsWaitingHuman = true;
    });

    it('detects critical urgency', () => {
      mockIntervention = {
        id: 'int-1',
        reason: 'Critical system failure',
        options: ['acknowledge'],
        context: {},
        timeout: 300,
      };

      render(<HumanInterventionModal onResolve={mockOnResolve} />);

      expect(screen.getByTestId('human-confirmation').dataset.urgency).toBe('critical');
    });

    it('detects high urgency for safety', () => {
      mockIntervention = {
        id: 'int-1',
        reason: 'Safety check required',
        options: ['confirm'],
        context: {},
        timeout: 300,
      };

      render(<HumanInterventionModal onResolve={mockOnResolve} />);

      expect(screen.getByTestId('human-confirmation').dataset.urgency).toBe('high');
    });

    it('detects medium urgency for confirmation', () => {
      mockIntervention = {
        id: 'int-1',
        reason: 'Please confirm action',
        options: ['yes', 'no'],
        context: {},
        timeout: 300,
      };

      render(<HumanInterventionModal onResolve={mockOnResolve} />);

      expect(screen.getByTestId('human-confirmation').dataset.urgency).toBe('medium');
    });

    it('defaults to low urgency', () => {
      mockIntervention = {
        id: 'int-1',
        reason: 'Simple question',
        options: ['ok'],
        context: {},
        timeout: 300,
      };

      render(<HumanInterventionModal onResolve={mockOnResolve} />);

      expect(screen.getByTestId('human-confirmation').dataset.urgency).toBe('low');
    });
  });

  describe('Timeout', () => {
    beforeEach(() => {
      mockIsWaitingHuman = true;
    });

    it('uses intervention timeout', () => {
      mockIntervention = {
        id: 'int-1',
        reason: 'Test',
        options: ['ok'],
        context: {},
        timeout: 120,
      };

      render(<HumanInterventionModal onResolve={mockOnResolve} />);

      expect(screen.getByTestId('timeout').textContent).toBe('120');
    });

    it('uses default timeout when not specified', () => {
      mockIntervention = {
        id: 'int-1',
        reason: 'Test',
        options: ['ok'],
        context: {},
      };

      render(
        <HumanInterventionModal
          onResolve={mockOnResolve}
          defaultTimeout={600}
        />
      );

      expect(screen.getByTestId('timeout').textContent).toBe('600');
    });
  });

  describe('Dismiss', () => {
    beforeEach(() => {
      mockIsWaitingHuman = true;
      mockIntervention = {
        id: 'int-1',
        reason: 'Test',
        options: ['ok'],
        context: {},
        timeout: 300,
      };
    });

    it('shows dismiss button when allowDismiss is true', () => {
      render(
        <HumanInterventionModal
          onResolve={mockOnResolve}
          onDismiss={mockOnDismiss}
          allowDismiss
        />
      );

      expect(screen.getByTestId('dismiss-button')).toBeInTheDocument();
    });

    it('does not show dismiss button when allowDismiss is false', () => {
      render(
        <HumanInterventionModal
          onResolve={mockOnResolve}
          onDismiss={mockOnDismiss}
          allowDismiss={false}
        />
      );

      expect(screen.queryByTestId('dismiss-button')).not.toBeInTheDocument();
    });

    it('calls onDismiss when dismiss button clicked', () => {
      render(
        <HumanInterventionModal
          onResolve={mockOnResolve}
          onDismiss={mockOnDismiss}
          allowDismiss
        />
      );

      fireEvent.click(screen.getByTestId('dismiss-button'));
      expect(mockOnDismiss).toHaveBeenCalled();
    });
  });

  describe('Keyboard Navigation', () => {
    beforeEach(() => {
      mockIsWaitingHuman = true;
      mockIntervention = {
        id: 'int-1',
        reason: 'Test',
        options: ['ok'],
        context: {},
        timeout: 300,
      };
    });

    it('calls onDismiss on Escape when allowDismiss is true', () => {
      render(
        <HumanInterventionModal
          onResolve={mockOnResolve}
          onDismiss={mockOnDismiss}
          allowDismiss
        />
      );

      fireEvent.keyDown(document, { key: 'Escape' });
      expect(mockOnDismiss).toHaveBeenCalled();
    });

    it('does not call onDismiss on Escape when allowDismiss is false', () => {
      render(
        <HumanInterventionModal
          onResolve={mockOnResolve}
          onDismiss={mockOnDismiss}
          allowDismiss={false}
        />
      );

      fireEvent.keyDown(document, { key: 'Escape' });
      expect(mockOnDismiss).not.toHaveBeenCalled();
    });
  });

  describe('Body Scroll Lock', () => {
    it('locks body scroll when modal opens', () => {
      mockIsWaitingHuman = true;
      mockIntervention = {
        id: 'int-1',
        reason: 'Test',
        options: ['ok'],
        context: {},
        timeout: 300,
      };

      render(<HumanInterventionModal onResolve={mockOnResolve} />);

      expect(document.body.style.overflow).toBe('hidden');
    });

    it('restores body scroll when modal closes', () => {
      mockIsWaitingHuman = true;
      mockIntervention = {
        id: 'int-1',
        reason: 'Test',
        options: ['ok'],
        context: {},
        timeout: 300,
      };

      const { unmount } = render(
        <HumanInterventionModal onResolve={mockOnResolve} />
      );

      expect(document.body.style.overflow).toBe('hidden');

      unmount();

      expect(document.body.style.overflow).toBe('');
    });
  });

  describe('Intervention ID', () => {
    it('passes intervention ID to HumanConfirmation', () => {
      mockIsWaitingHuman = true;
      mockIntervention = {
        id: 'unique-intervention-id',
        reason: 'Test',
        options: ['ok'],
        context: {},
        timeout: 300,
      };

      render(<HumanInterventionModal onResolve={mockOnResolve} />);

      expect(screen.getByTestId('id').textContent).toBe('unique-intervention-id');
    });
  });
});
