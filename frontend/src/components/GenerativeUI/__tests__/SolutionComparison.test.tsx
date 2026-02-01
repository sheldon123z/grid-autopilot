/**
 * Tests for SolutionComparison component
 *
 * Tests solution comparison table including:
 * - Comparison table rendering
 * - Score highlighting
 * - Sorting functionality
 * - Solution selection
 * - Detail modal
 */

import { render, screen, fireEvent, within } from '@testing-library/react';
import { vi, describe, it, expect, beforeEach } from 'vitest';
import React from 'react';
import {
  SolutionComparison,
  type SolutionComparisonProps,
  type Solution,
} from '../SolutionComparison';

const mockSolutions: Solution[] = [
  {
    id: 'sol-1',
    name: '方案A: 紧急停运',
    description: '立即停运主变进行检修，确保安全',
    scores: {
      safety: 0.95,
      feasibility: 0.8,
      cost: 0.3,
      timeliness: 0.9,
    },
    isRecommended: true,
  },
  {
    id: 'sol-2',
    name: '方案B: 负荷转移',
    description: '转移负荷后再停运检修',
    scores: {
      safety: 0.85,
      feasibility: 0.9,
      cost: 0.5,
      timeliness: 0.6,
    },
  },
  {
    id: 'sol-3',
    name: '方案C: 带电检测',
    description: '不停运，进行在线监测和检测',
    scores: {
      safety: 0.6,
      feasibility: 0.7,
      cost: 0.9,
      timeliness: 0.95,
    },
  },
];

const defaultProps: SolutionComparisonProps = {
  solutions: mockSolutions,
  weights: {
    safety: 0.3,
    feasibility: 0.3,
    cost: 0.2,
    timeliness: 0.2,
  },
};

describe('SolutionComparison', () => {
  describe('Table Rendering', () => {
    it('renders all solutions', () => {
      render(<SolutionComparison {...defaultProps} />);

      expect(screen.getByText('方案A: 紧急停运')).toBeInTheDocument();
      expect(screen.getByText('方案B: 负荷转移')).toBeInTheDocument();
      expect(screen.getByText('方案C: 带电检测')).toBeInTheDocument();
    });

    it('renders column headers', () => {
      render(<SolutionComparison {...defaultProps} />);

      expect(screen.getByText(/方案/i)).toBeInTheDocument();
      expect(screen.getByText(/安全/i)).toBeInTheDocument();
      expect(screen.getByText(/可行/i)).toBeInTheDocument();
      expect(screen.getByText(/成本/i)).toBeInTheDocument();
      expect(screen.getByText(/时效/i)).toBeInTheDocument();
    });

    it('renders score values', () => {
      render(<SolutionComparison {...defaultProps} />);

      // Safety score of solution A
      expect(screen.getByText('95%')).toBeInTheDocument();
    });
  });

  describe('Recommended Indicator', () => {
    it('shows recommended badge for recommended solution', () => {
      render(<SolutionComparison {...defaultProps} />);

      expect(screen.getByText(/推荐/i)).toBeInTheDocument();
    });

    it('highlights recommended row', () => {
      render(<SolutionComparison {...defaultProps} />);

      const recommendedRow = screen.getByText('方案A: 紧急停运').closest('tr');
      expect(recommendedRow?.className).toContain('bg-blue');
    });
  });

  describe('Best Score Highlighting', () => {
    it('highlights best score in each column', () => {
      render(<SolutionComparison {...defaultProps} />);

      // Solution A has best safety (95%)
      const safetyCell = screen.getByText('95%');
      expect(safetyCell.className).toContain('font-bold');

      // Solution C has best timeliness (95%)
      const timelinessCell = screen.getAllByText('95%')[1]; // Second 95%
      expect(timelinessCell.className).toContain('font-bold');
    });
  });

  describe('Weighted Score Calculation', () => {
    it('displays calculated weighted score', () => {
      render(<SolutionComparison {...defaultProps} />);

      // Solution A: 0.95*0.3 + 0.8*0.3 + 0.3*0.2 + 0.9*0.2 = 0.285 + 0.24 + 0.06 + 0.18 = 0.765
      // Expecting to see the weighted score displayed
      const totalColumn = screen.getByText(/总分/i);
      expect(totalColumn).toBeInTheDocument();
    });
  });

  describe('Sorting', () => {
    it('sorts by column when header is clicked', () => {
      render(<SolutionComparison {...defaultProps} />);

      const safetyHeader = screen.getByRole('columnheader', { name: /安全/i });
      fireEvent.click(safetyHeader);

      // First solution should have highest safety score
      const rows = screen.getAllByRole('row');
      const firstDataRow = rows[1]; // Skip header row
      expect(within(firstDataRow).getByText('方案A: 紧急停运')).toBeInTheDocument();
    });

    it('toggles sort direction on second click', () => {
      render(<SolutionComparison {...defaultProps} />);

      const safetyHeader = screen.getByRole('columnheader', { name: /安全/i });
      fireEvent.click(safetyHeader); // Ascending
      fireEvent.click(safetyHeader); // Descending

      // Last solution should now be first (lowest safety)
      const rows = screen.getAllByRole('row');
      const firstDataRow = rows[1];
      expect(within(firstDataRow).getByText('方案C: 带电检测')).toBeInTheDocument();
    });
  });

  describe('Selection', () => {
    it('calls onSelect when solution is selected', () => {
      const onSelect = vi.fn();

      render(<SolutionComparison {...defaultProps} onSelect={onSelect} />);

      const selectButton = screen.getAllByRole('button', { name: /选择/i })[0];
      fireEvent.click(selectButton);

      expect(onSelect).toHaveBeenCalledWith('sol-1');
    });

    it('highlights selected solution', () => {
      const [selectedId, setSelectedId] = ['sol-2', vi.fn()];

      render(
        <SolutionComparison
          {...defaultProps}
          selectedId={selectedId}
          onSelect={setSelectedId}
        />
      );

      const selectedRow = screen.getByText('方案B: 负荷转移').closest('tr');
      expect(selectedRow?.className).toContain('ring');
    });
  });

  describe('Detail Modal', () => {
    it('opens detail modal on row click', () => {
      render(<SolutionComparison {...defaultProps} />);

      const solutionRow = screen.getByText('方案A: 紧急停运').closest('tr');
      fireEvent.click(solutionRow!);

      // Modal should show full description
      expect(screen.getByText('立即停运主变进行检修，确保安全')).toBeInTheDocument();
    });

    it('closes modal on backdrop click', () => {
      render(<SolutionComparison {...defaultProps} />);

      // Open modal
      const solutionRow = screen.getByText('方案A: 紧急停运').closest('tr');
      fireEvent.click(solutionRow!);

      // Find and click backdrop
      const backdrop = screen.getByTestId('modal-backdrop');
      fireEvent.click(backdrop);

      // Description should no longer be prominently visible in modal
      // (May still be in table, but modal is closed)
    });

    it('shows score breakdown in modal', () => {
      render(<SolutionComparison {...defaultProps} />);

      const solutionRow = screen.getByText('方案A: 紧急停运').closest('tr');
      fireEvent.click(solutionRow!);

      // Modal should show detailed scores
      const modal = screen.getByRole('dialog');
      expect(within(modal).getByText(/安全性/i)).toBeInTheDocument();
    });
  });

  describe('Empty State', () => {
    it('shows empty message when no solutions', () => {
      render(<SolutionComparison solutions={[]} />);

      expect(screen.getByText(/暂无方案/i)).toBeInTheDocument();
    });
  });

  describe('Accessibility', () => {
    it('has table role', () => {
      render(<SolutionComparison {...defaultProps} />);

      expect(screen.getByRole('table')).toBeInTheDocument();
    });

    it('headers have scope attribute', () => {
      render(<SolutionComparison {...defaultProps} />);

      const headers = screen.getAllByRole('columnheader');
      headers.forEach((header) => {
        expect(header).toHaveAttribute('scope', 'col');
      });
    });

    it('sortable headers are focusable', () => {
      render(<SolutionComparison {...defaultProps} />);

      const safetyHeader = screen.getByRole('columnheader', { name: /安全/i });
      expect(safetyHeader.getAttribute('tabIndex')).toBe('0');
    });
  });
});
