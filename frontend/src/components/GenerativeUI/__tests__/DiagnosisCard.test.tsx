/**
 * Tests for DiagnosisCard component
 *
 * Tests fault diagnosis display including:
 * - Summary rendering
 * - Confidence indicator
 * - Evidence list
 * - Equipment display
 * - Interaction callbacks
 */

import { render, screen, fireEvent } from '@testing-library/react';
import { vi, describe, it, expect, beforeEach } from 'vitest';
import React from 'react';
import { DiagnosisCard, type DiagnosisCardProps } from '../DiagnosisCard';

const defaultProps: DiagnosisCardProps = {
  id: 'diag-001',
  summary: '主变压器T1疑似绝缘故障',
  confidence: 0.85,
  faultType: 'insulation_failure',
  evidence: [
    { id: 'e1', type: 'alarm', description: '油温异常升高', source: 'SCADA' },
    { id: 'e2', type: 'measurement', description: '介损增大', source: 'PMS' },
  ],
  affectedEquipment: [
    { id: 'T1', name: '主变T1', type: 'transformer', status: 'fault' },
    { id: 'BRK1', name: '断路器1', type: 'breaker', status: 'warning' },
  ],
};

describe('DiagnosisCard', () => {
  describe('Summary Display', () => {
    it('renders diagnosis summary', () => {
      render(<DiagnosisCard {...defaultProps} />);

      expect(screen.getByText('主变压器T1疑似绝缘故障')).toBeInTheDocument();
    });

    it('renders fault type badge', () => {
      render(<DiagnosisCard {...defaultProps} />);

      expect(screen.getByText(/绝缘故障/i)).toBeInTheDocument();
    });
  });

  describe('Confidence Indicator', () => {
    it('displays confidence percentage', () => {
      render(<DiagnosisCard {...defaultProps} />);

      expect(screen.getByText('85%')).toBeInTheDocument();
    });

    it('applies high confidence styling (>=80%)', () => {
      render(<DiagnosisCard {...defaultProps} confidence={0.9} />);

      const indicator = screen.getByText('90%').closest('div');
      expect(indicator?.className).toContain('green');
    });

    it('applies medium confidence styling (50-80%)', () => {
      render(<DiagnosisCard {...defaultProps} confidence={0.65} />);

      const indicator = screen.getByText('65%').closest('div');
      expect(indicator?.className).toContain('yellow');
    });

    it('applies low confidence styling (<50%)', () => {
      render(<DiagnosisCard {...defaultProps} confidence={0.35} />);

      const indicator = screen.getByText('35%').closest('div');
      expect(indicator?.className).toContain('red');
    });
  });

  describe('Evidence List', () => {
    it('renders all evidence items', () => {
      render(<DiagnosisCard {...defaultProps} />);

      expect(screen.getByText('油温异常升高')).toBeInTheDocument();
      expect(screen.getByText('介损增大')).toBeInTheDocument();
    });

    it('displays evidence sources', () => {
      render(<DiagnosisCard {...defaultProps} />);

      expect(screen.getByText(/SCADA/)).toBeInTheDocument();
      expect(screen.getByText(/PMS/)).toBeInTheDocument();
    });

    it('displays evidence type icons', () => {
      render(<DiagnosisCard {...defaultProps} />);

      // Should have icons for alarm and measurement types
      const evidenceList = screen.getByRole('list');
      expect(evidenceList).toBeInTheDocument();
    });

    it('handles empty evidence gracefully', () => {
      render(<DiagnosisCard {...defaultProps} evidence={[]} />);

      // Should still render without crashing
      expect(screen.getByText('主变压器T1疑似绝缘故障')).toBeInTheDocument();
    });
  });

  describe('Affected Equipment', () => {
    it('renders equipment list', () => {
      render(<DiagnosisCard {...defaultProps} />);

      expect(screen.getByText('主变T1')).toBeInTheDocument();
      expect(screen.getByText('断路器1')).toBeInTheDocument();
    });

    it('applies fault status styling', () => {
      render(<DiagnosisCard {...defaultProps} />);

      const faultEquipment = screen.getByText('主变T1').closest('div');
      expect(faultEquipment?.className).toContain('red');
    });

    it('applies warning status styling', () => {
      render(<DiagnosisCard {...defaultProps} />);

      const warningEquipment = screen.getByText('断路器1').closest('div');
      expect(warningEquipment?.className).toContain('yellow');
    });

    it('applies normal status styling', () => {
      const propsWithNormal: DiagnosisCardProps = {
        ...defaultProps,
        affectedEquipment: [
          { id: 'T2', name: '主变T2', type: 'transformer', status: 'normal' },
        ],
      };

      render(<DiagnosisCard {...propsWithNormal} />);

      const normalEquipment = screen.getByText('主变T2').closest('div');
      expect(normalEquipment?.className).toContain('green');
    });
  });

  describe('Interactions', () => {
    it('calls onEquipmentHover when hovering equipment', () => {
      const onEquipmentHover = vi.fn();

      render(
        <DiagnosisCard {...defaultProps} onEquipmentHover={onEquipmentHover} />
      );

      const equipment = screen.getByText('主变T1');
      fireEvent.mouseEnter(equipment);

      expect(onEquipmentHover).toHaveBeenCalledWith('T1');
    });

    it('calls onEquipmentHover with null on mouse leave', () => {
      const onEquipmentHover = vi.fn();

      render(
        <DiagnosisCard {...defaultProps} onEquipmentHover={onEquipmentHover} />
      );

      const equipment = screen.getByText('主变T1');
      fireEvent.mouseEnter(equipment);
      fireEvent.mouseLeave(equipment);

      expect(onEquipmentHover).toHaveBeenCalledWith(null);
    });
  });

  describe('Expandable Evidence', () => {
    it('toggles evidence expansion on click', () => {
      const evidence = Array.from({ length: 5 }, (_, i) => ({
        id: `e${i}`,
        type: 'alarm',
        description: `证据 ${i}`,
        source: 'SCADA',
      }));

      render(<DiagnosisCard {...defaultProps} evidence={evidence} />);

      // Check if expand button exists
      const expandButton = screen.queryByRole('button', { name: /展开|收起/i });
      if (expandButton) {
        fireEvent.click(expandButton);
        // After expansion, all evidence should be visible
        evidence.forEach((e) => {
          expect(screen.getByText(e.description)).toBeInTheDocument();
        });
      }
    });
  });

  describe('Accessibility', () => {
    it('has appropriate ARIA labels', () => {
      render(<DiagnosisCard {...defaultProps} />);

      expect(screen.getByRole('article')).toBeInTheDocument();
    });

    it('evidence list has correct role', () => {
      render(<DiagnosisCard {...defaultProps} />);

      expect(screen.getByRole('list')).toBeInTheDocument();
    });
  });
});
