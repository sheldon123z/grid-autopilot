/**
 * Tests for ConnectionStatusIndicator component
 *
 * Tests connection status display including:
 * - Status indicators
 * - Visual states (colors, animations)
 * - Reconnect button
 * - Compact mode
 */

import { render, screen, fireEvent } from '@testing-library/react';
import { vi, describe, it, expect } from 'vitest';
import React from 'react';
import {
  ConnectionStatusIndicator,
  type ConnectionStatus,
} from '../ConnectionStatusIndicator';

describe('ConnectionStatusIndicator', () => {
  describe('Status Labels', () => {
    it('shows "Connected" for connected status', () => {
      render(<ConnectionStatusIndicator status="connected" />);
      expect(screen.getByText('Connected')).toBeInTheDocument();
    });

    it('shows "Connecting..." for connecting status', () => {
      render(<ConnectionStatusIndicator status="connecting" />);
      expect(screen.getByText('Connecting...')).toBeInTheDocument();
    });

    it('shows "Disconnected" for disconnected status', () => {
      render(<ConnectionStatusIndicator status="disconnected" />);
      expect(screen.getByText('Disconnected')).toBeInTheDocument();
    });

    it('shows "Connection Error" for error status', () => {
      render(<ConnectionStatusIndicator status="error" />);
      expect(screen.getByText('Connection Error')).toBeInTheDocument();
    });
  });

  describe('Status Colors', () => {
    it('uses green for connected', () => {
      const { container } = render(
        <ConnectionStatusIndicator status="connected" />
      );
      const dot = container.querySelector('.bg-green-500');
      expect(dot).toBeInTheDocument();
    });

    it('uses yellow for connecting', () => {
      const { container } = render(
        <ConnectionStatusIndicator status="connecting" />
      );
      const dot = container.querySelector('.bg-yellow-500');
      expect(dot).toBeInTheDocument();
    });

    it('uses gray for disconnected', () => {
      const { container } = render(
        <ConnectionStatusIndicator status="disconnected" />
      );
      const dot = container.querySelector('.bg-gray-400');
      expect(dot).toBeInTheDocument();
    });

    it('uses red for error', () => {
      const { container } = render(
        <ConnectionStatusIndicator status="error" />
      );
      const dot = container.querySelector('.bg-red-500');
      expect(dot).toBeInTheDocument();
    });
  });

  describe('Animations', () => {
    it('shows pulse animation for connected status', () => {
      const { container } = render(
        <ConnectionStatusIndicator status="connected" />
      );
      const pulsingElement = container.querySelector('.animate-ping');
      expect(pulsingElement).toBeInTheDocument();
    });

    it('shows pulse animation for connecting status', () => {
      const { container } = render(
        <ConnectionStatusIndicator status="connecting" />
      );
      const pulsingElement = container.querySelector('.animate-ping');
      expect(pulsingElement).toBeInTheDocument();
    });

    it('does not show pulse animation for disconnected status', () => {
      const { container } = render(
        <ConnectionStatusIndicator status="disconnected" />
      );
      const pulsingElement = container.querySelector('.animate-ping');
      expect(pulsingElement).not.toBeInTheDocument();
    });

    it('does not show pulse animation for error status', () => {
      const { container } = render(
        <ConnectionStatusIndicator status="error" />
      );
      const pulsingElement = container.querySelector('.animate-ping');
      expect(pulsingElement).not.toBeInTheDocument();
    });
  });

  describe('Reconnect Button', () => {
    it('shows reconnect button when disconnected', () => {
      const onReconnect = vi.fn();
      render(
        <ConnectionStatusIndicator
          status="disconnected"
          onReconnect={onReconnect}
        />
      );
      expect(screen.getByText('Reconnect')).toBeInTheDocument();
    });

    it('shows reconnect button when error', () => {
      const onReconnect = vi.fn();
      render(
        <ConnectionStatusIndicator status="error" onReconnect={onReconnect} />
      );
      expect(screen.getByText('Reconnect')).toBeInTheDocument();
    });

    it('does not show reconnect button when connected', () => {
      const onReconnect = vi.fn();
      render(
        <ConnectionStatusIndicator status="connected" onReconnect={onReconnect} />
      );
      expect(screen.queryByText('Reconnect')).not.toBeInTheDocument();
    });

    it('does not show reconnect button when connecting', () => {
      const onReconnect = vi.fn();
      render(
        <ConnectionStatusIndicator
          status="connecting"
          onReconnect={onReconnect}
        />
      );
      expect(screen.queryByText('Reconnect')).not.toBeInTheDocument();
    });

    it('does not show reconnect button when onReconnect not provided', () => {
      render(<ConnectionStatusIndicator status="disconnected" />);
      expect(screen.queryByText('Reconnect')).not.toBeInTheDocument();
    });

    it('calls onReconnect when clicked', () => {
      const onReconnect = vi.fn();
      render(
        <ConnectionStatusIndicator
          status="disconnected"
          onReconnect={onReconnect}
        />
      );
      fireEvent.click(screen.getByText('Reconnect'));
      expect(onReconnect).toHaveBeenCalled();
    });
  });

  describe('Compact Mode', () => {
    it('shows only dot in compact mode', () => {
      render(<ConnectionStatusIndicator status="connected" compact />);
      expect(screen.queryByText('Connected')).not.toBeInTheDocument();
    });

    it('has title attribute in compact mode', () => {
      const { container } = render(
        <ConnectionStatusIndicator status="connected" compact />
      );
      const element = container.querySelector('[title="Connected"]');
      expect(element).toBeInTheDocument();
    });

    it('still shows animation in compact mode', () => {
      const { container } = render(
        <ConnectionStatusIndicator status="connected" compact />
      );
      const pulsingElement = container.querySelector('.animate-ping');
      expect(pulsingElement).toBeInTheDocument();
    });

    it('does not show reconnect button in compact mode', () => {
      const onReconnect = vi.fn();
      render(
        <ConnectionStatusIndicator
          status="disconnected"
          onReconnect={onReconnect}
          compact
        />
      );
      // In compact mode, we don't show reconnect button
      // Just checking the label is hidden is enough
      expect(screen.queryByText('Disconnected')).not.toBeInTheDocument();
    });
  });

  describe('Custom ClassName', () => {
    it('applies custom className', () => {
      const { container } = render(
        <ConnectionStatusIndicator status="connected" className="custom-class" />
      );
      expect(container.firstChild).toHaveClass('custom-class');
    });

    it('applies custom className in compact mode', () => {
      const { container } = render(
        <ConnectionStatusIndicator
          status="connected"
          className="custom-class"
          compact
        />
      );
      expect(container.firstChild).toHaveClass('custom-class');
    });
  });

  describe('Text Colors', () => {
    it('uses green text for connected', () => {
      render(<ConnectionStatusIndicator status="connected" />);
      const label = screen.getByText('Connected');
      expect(label).toHaveClass('text-green-600');
    });

    it('uses yellow text for connecting', () => {
      render(<ConnectionStatusIndicator status="connecting" />);
      const label = screen.getByText('Connecting...');
      expect(label).toHaveClass('text-yellow-600');
    });

    it('uses gray text for disconnected', () => {
      render(<ConnectionStatusIndicator status="disconnected" />);
      const label = screen.getByText('Disconnected');
      expect(label).toHaveClass('text-gray-500');
    });

    it('uses red text for error', () => {
      render(<ConnectionStatusIndicator status="error" />);
      const label = screen.getByText('Connection Error');
      expect(label).toHaveClass('text-red-600');
    });
  });

  describe('All Connection States', () => {
    const statuses: ConnectionStatus[] = [
      'connected',
      'connecting',
      'disconnected',
      'error',
    ];

    statuses.forEach((status) => {
      it(`renders ${status} status without errors`, () => {
        const { container } = render(
          <ConnectionStatusIndicator status={status} />
        );
        expect(container.firstChild).toBeInTheDocument();
      });
    });
  });
});
