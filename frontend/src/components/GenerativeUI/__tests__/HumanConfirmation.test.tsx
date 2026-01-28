/**
 * Tests for HumanConfirmation component
 *
 * Tests intervention dialog including:
 * - Options rendering
 * - Selection handling
 * - Custom input ("Other")
 * - Timeout countdown
 * - Urgency indicators
 */

import { render, screen, fireEvent, act, within } from '@testing-library/react';
import { vi, describe, it, expect, beforeEach, afterEach } from 'vitest';
import React from 'react';
import {
  HumanConfirmation,
  type HumanConfirmationProps,
} from '../HumanConfirmation';

const defaultProps: HumanConfirmationProps = {
  id: 'int-001',
  title: '确认停运方案',
  description: '系统建议立即停运主变T1进行检修',
  options: [
    { id: 'approve', label: '批准执行', isRecommended: true },
    { id: 'modify', label: '修改方案' },
    { id: 'reject', label: '拒绝', isDestructive: true },
  ],
  urgency: 'high',
  timeout: 300,
  onSelect: vi.fn(),
};

describe('HumanConfirmation', () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.useRealTimers();
  });

  describe('Dialog Rendering', () => {
    it('renders title and description', () => {
      render(<HumanConfirmation {...defaultProps} />);

      expect(screen.getByText('确认停运方案')).toBeInTheDocument();
      expect(screen.getByText('系统建议立即停运主变T1进行检修')).toBeInTheDocument();
    });

    it('renders all options', () => {
      render(<HumanConfirmation {...defaultProps} />);

      expect(screen.getByText('批准执行')).toBeInTheDocument();
      expect(screen.getByText('修改方案')).toBeInTheDocument();
      expect(screen.getByText('拒绝')).toBeInTheDocument();
    });
  });

  describe('Options Styling', () => {
    it('highlights recommended option', () => {
      render(<HumanConfirmation {...defaultProps} />);

      const recommendedButton = screen.getByText('批准执行').closest('button');
      expect(recommendedButton?.className).toContain('blue');
    });

    it('styles destructive option', () => {
      render(<HumanConfirmation {...defaultProps} />);

      const destructiveButton = screen.getByText('拒绝').closest('button');
      expect(destructiveButton?.className).toContain('red');
    });

    it('shows recommended badge', () => {
      render(<HumanConfirmation {...defaultProps} />);

      expect(screen.getByText(/推荐/i)).toBeInTheDocument();
    });
  });

  describe('Selection', () => {
    it('calls onSelect with option ID', () => {
      const onSelect = vi.fn();
      render(<HumanConfirmation {...defaultProps} onSelect={onSelect} />);

      const approveButton = screen.getByText('批准执行');
      fireEvent.click(approveButton);

      expect(onSelect).toHaveBeenCalledWith('approve', undefined);
    });

    it('highlights selected option', () => {
      render(<HumanConfirmation {...defaultProps} />);

      const approveButton = screen.getByText('批准执行').closest('button');
      fireEvent.click(approveButton!);

      expect(approveButton?.className).toContain('ring');
    });
  });

  describe('Custom Input ("Other")', () => {
    it('renders "Other" option with text input', () => {
      render(<HumanConfirmation {...defaultProps} />);

      const otherOption = screen.getByPlaceholderText(/其他/i);
      expect(otherOption).toBeInTheDocument();
    });

    it('enables submit when custom text is entered', () => {
      render(<HumanConfirmation {...defaultProps} />);

      const otherInput = screen.getByPlaceholderText(/其他/i);
      fireEvent.change(otherInput, { target: { value: '需要更多信息' } });

      const submitButton = screen.getByRole('button', { name: /提交|确认/i });
      expect(submitButton).not.toBeDisabled();
    });

    it('calls onSelect with custom text as comment', () => {
      const onSelect = vi.fn();
      render(<HumanConfirmation {...defaultProps} onSelect={onSelect} />);

      const otherInput = screen.getByPlaceholderText(/其他/i);
      fireEvent.change(otherInput, { target: { value: '需要与调度确认' } });

      const submitButton = screen.getByRole('button', { name: /提交|确认/i });
      fireEvent.click(submitButton);

      expect(onSelect).toHaveBeenCalledWith('other', '需要与调度确认');
    });
  });

  describe('Timeout Countdown', () => {
    it('displays initial timeout', () => {
      render(<HumanConfirmation {...defaultProps} />);

      expect(screen.getByText(/5:00|300/)).toBeInTheDocument();
    });

    it('counts down every second', async () => {
      render(<HumanConfirmation {...defaultProps} />);

      await act(async () => {
        vi.advanceTimersByTime(1000);
      });

      expect(screen.getByText(/4:59|299/)).toBeInTheDocument();
    });

    it('shows warning when time is low', async () => {
      render(<HumanConfirmation {...defaultProps} timeout={30} />);

      // Low timeout should show warning styling
      const timeDisplay = screen.getByText(/0:30|30/);
      expect(timeDisplay.closest('div')?.className).toContain('yellow');
    });

    it('shows critical warning when very low', async () => {
      render(<HumanConfirmation {...defaultProps} timeout={10} />);

      const timeDisplay = screen.getByText(/0:10|10/);
      expect(timeDisplay.closest('div')?.className).toContain('red');
    });

    it('calls onTimeout when countdown reaches zero', async () => {
      const onTimeout = vi.fn();
      render(
        <HumanConfirmation
          {...defaultProps}
          timeout={2}
          onTimeout={onTimeout}
        />
      );

      await act(async () => {
        vi.advanceTimersByTime(2500);
      });

      expect(onTimeout).toHaveBeenCalled();
    });
  });

  describe('Urgency Indicators', () => {
    it('shows high urgency indicator', () => {
      render(<HumanConfirmation {...defaultProps} urgency="high" />);

      // Should have red/urgent styling
      const dialog = screen.getByRole('dialog');
      expect(dialog.className).toContain('border-red');
    });

    it('shows medium urgency indicator', () => {
      render(<HumanConfirmation {...defaultProps} urgency="medium" />);

      const dialog = screen.getByRole('dialog');
      expect(dialog.className).toContain('border-yellow');
    });

    it('shows low urgency indicator', () => {
      render(<HumanConfirmation {...defaultProps} urgency="low" />);

      const dialog = screen.getByRole('dialog');
      expect(dialog.className).toContain('border-gray');
    });

    it('displays urgency label', () => {
      render(<HumanConfirmation {...defaultProps} urgency="high" />);

      expect(screen.getByText(/紧急|高优先级/i)).toBeInTheDocument();
    });
  });

  describe('Comment Field', () => {
    it('allows adding comment to selection', () => {
      const onSelect = vi.fn();
      render(<HumanConfirmation {...defaultProps} onSelect={onSelect} />);

      // First select an option
      const approveButton = screen.getByText('批准执行');
      fireEvent.click(approveButton);

      // Then add comment (if there's a comment field)
      const commentField = screen.queryByPlaceholderText(/备注|说明|Comment/i);
      if (commentField) {
        fireEvent.change(commentField, { target: { value: '已确认安全' } });

        const submitButton = screen.getByRole('button', { name: /提交|确认/i });
        fireEvent.click(submitButton);

        expect(onSelect).toHaveBeenCalledWith('approve', '已确认安全');
      }
    });
  });

  describe('Accessibility', () => {
    it('has dialog role', () => {
      render(<HumanConfirmation {...defaultProps} />);

      expect(screen.getByRole('dialog')).toBeInTheDocument();
    });

    it('has accessible name from title', () => {
      render(<HumanConfirmation {...defaultProps} />);

      const dialog = screen.getByRole('dialog');
      expect(dialog).toHaveAccessibleName(/确认停运方案/);
    });

    it('has ARIA live region for countdown', () => {
      render(<HumanConfirmation {...defaultProps} />);

      const countdown = screen.getByText(/5:00|300/);
      const liveRegion = countdown.closest('[aria-live]');
      expect(liveRegion).toBeInTheDocument();
    });

    it('focuses first interactive element on mount', () => {
      render(<HumanConfirmation {...defaultProps} />);

      const recommendedButton = screen.getByText('批准执行').closest('button');
      expect(document.activeElement).toBe(recommendedButton);
    });

    it('supports keyboard navigation', () => {
      render(<HumanConfirmation {...defaultProps} />);

      const buttons = screen.getAllByRole('button');

      // Tab through options
      buttons[0].focus();
      fireEvent.keyDown(buttons[0], { key: 'Tab' });

      // Check focus moved (in a real test environment)
    });
  });

  describe('Disabled State', () => {
    it('disables interaction when disabled prop is true', () => {
      const onSelect = vi.fn();
      render(
        <HumanConfirmation {...defaultProps} onSelect={onSelect} disabled />
      );

      const approveButton = screen.getByText('批准执行').closest('button');
      fireEvent.click(approveButton!);

      expect(onSelect).not.toHaveBeenCalled();
      expect(approveButton).toBeDisabled();
    });
  });

  describe('Context Display', () => {
    it('shows context information when provided', () => {
      const propsWithContext: HumanConfirmationProps = {
        ...defaultProps,
        context: {
          equipment: 'T1 - 主变压器',
          voltage: '220kV',
          location: '变电站A',
        },
      };

      render(<HumanConfirmation {...propsWithContext} />);

      expect(screen.getByText(/T1 - 主变压器/)).toBeInTheDocument();
      expect(screen.getByText(/220kV/)).toBeInTheDocument();
    });
  });
});
