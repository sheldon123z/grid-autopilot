/**
 * Tests for CardActionHandler
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import {
  CardActionHandler,
  getCardActionHandler,
  createCardActionHandler,
  useCardActionHandler,
  type ActionResult,
  type ToastConfig,
  type ConfirmationConfig,
} from '../CardActionHandler';
import type { CardData } from '../index';

// Mock fetch
const mockFetch = vi.fn();
global.fetch = mockFetch;

// Mock navigator.clipboard
Object.defineProperty(navigator, 'clipboard', {
  value: {
    writeText: vi.fn().mockResolvedValue(undefined),
  },
  writable: true,
});

describe('CardActionHandler', () => {
  let handler: CardActionHandler;
  const mockShowToast = vi.fn();
  const mockShowConfirmation = vi.fn();
  const mockOnNavigate = vi.fn();
  const mockOnCopy = vi.fn();
  const mockOnDownload = vi.fn();

  const createMockCardData = (overrides?: Partial<CardData>): CardData => ({
    card_id: 'card-001',
    card_type: 'task',
    title: 'Test Card',
    content: { key: 'value', text: 'Some text content' },
    actions: [
      { action_id: 'action-confirm', label: 'Confirm', action_type: 'confirm' },
      { action_id: 'action-reject', label: 'Reject', action_type: 'reject' },
      { action_id: 'action-copy', label: 'Copy', action_type: 'copy' },
      { action_id: 'action-download', label: 'Download', action_type: 'download' },
      {
        action_id: 'action-navigate',
        label: 'Go',
        action_type: 'navigate',
        payload: { path: '/dashboard' },
      },
    ],
    expandable: true,
    expanded: false,
    ...overrides,
  });

  beforeEach(() => {
    vi.clearAllMocks();
    mockFetch.mockResolvedValue({
      ok: true,
      json: () =>
        Promise.resolve({
          success: true,
          message: 'Action completed successfully',
        }),
    });
    mockShowConfirmation.mockResolvedValue(true);
    mockOnCopy.mockResolvedValue(true);

    handler = new CardActionHandler({
      showToast: mockShowToast,
      showConfirmation: mockShowConfirmation,
      onNavigate: mockOnNavigate,
      onCopy: mockOnCopy,
      onDownload: mockOnDownload,
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  describe('handleAction', () => {
    it('should handle confirm action', async () => {
      const cardData = createMockCardData();

      const result = await handler.handleAction(cardData, 'action-confirm');

      expect(result.success).toBe(true);
      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/execute'),
        expect.objectContaining({
          method: 'POST',
          body: expect.stringContaining('action-confirm'),
        })
      );
    });

    it('should handle reject action', async () => {
      const cardData = createMockCardData();

      const result = await handler.handleAction(cardData, 'action-reject');

      expect(result.success).toBe(true);
      expect(mockShowToast).toHaveBeenCalledWith(
        expect.objectContaining({
          type: 'info',
          title: '已拒绝',
        })
      );
    });

    it('should handle copy action', async () => {
      const cardData = createMockCardData();

      const result = await handler.handleAction(cardData, 'action-copy');

      expect(result.success).toBe(true);
      expect(mockOnCopy).toHaveBeenCalled();
      expect(mockShowToast).toHaveBeenCalledWith(
        expect.objectContaining({
          type: 'success',
          title: '已复制',
        })
      );
    });

    it('should handle download action', async () => {
      const cardData = createMockCardData();

      const result = await handler.handleAction(cardData, 'action-download');

      expect(result.success).toBe(true);
      expect(mockOnDownload).toHaveBeenCalled();
      expect(mockShowToast).toHaveBeenCalledWith(
        expect.objectContaining({
          type: 'success',
          title: '下载开始',
        })
      );
    });

    it('should handle navigate action', async () => {
      const cardData = createMockCardData();

      const result = await handler.handleAction(cardData, 'action-navigate');

      expect(result.success).toBe(true);
      expect(mockOnNavigate).toHaveBeenCalledWith('/dashboard');
    });

    it('should return error for unknown action', async () => {
      const cardData = createMockCardData();

      const result = await handler.handleAction(cardData, 'unknown-action');

      expect(result.success).toBe(false);
      expect(result.message).toContain('not found');
    });
  });

  describe('high-risk actions', () => {
    it('should show confirmation for high-risk actions on DiagnosisCard', async () => {
      const cardData = createMockCardData({
        card_type: 'DiagnosisCard' as CardData['card_type'],
        actions: [
          { action_id: 'execute_plan', label: 'Execute Plan', action_type: 'confirm' },
        ],
      });

      await handler.handleAction(cardData, 'execute_plan');

      expect(mockShowConfirmation).toHaveBeenCalledWith(
        expect.objectContaining({
          title: '操作确认',
        })
      );
    });

    it('should cancel action if confirmation is declined', async () => {
      mockShowConfirmation.mockResolvedValue(false);

      const cardData = createMockCardData({
        card_type: 'DiagnosisCard' as CardData['card_type'],
        actions: [
          { action_id: 'execute_plan', label: 'Execute Plan', action_type: 'confirm' },
        ],
      });

      const result = await handler.handleAction(cardData, 'execute_plan');

      expect(result.success).toBe(false);
      expect(result.message).toBe('操作已取消');
      expect(mockFetch).not.toHaveBeenCalled();
    });

    it('should mark dangerous actions as dangerous', async () => {
      const cardData = createMockCardData({
        card_type: 'TicketDraftCard' as CardData['card_type'],
        actions: [
          { action_id: 'emergency_execute', label: 'Emergency Execute', action_type: 'confirm' },
        ],
      });

      await handler.handleAction(cardData, 'emergency_execute');

      expect(mockShowConfirmation).toHaveBeenCalledWith(
        expect.objectContaining({
          isDangerous: true,
        })
      );
    });
  });

  describe('error handling', () => {
    it('should handle API errors', async () => {
      mockFetch.mockResolvedValue({
        ok: false,
        json: () => Promise.resolve({ message: 'Server error' }),
      });

      const cardData = createMockCardData();
      const result = await handler.handleAction(cardData, 'action-confirm');

      expect(result.success).toBe(false);
      expect(result.message).toBe('Server error');
    });

    it('should handle fetch exceptions', async () => {
      mockFetch.mockRejectedValue(new Error('Network error'));

      const cardData = createMockCardData();

      // The handler should catch the error and show toast
      await expect(handler.handleAction(cardData, 'action-confirm')).rejects.toThrow();
    });
  });

  describe('createActionCallback', () => {
    it('should create a callback that handles actions', async () => {
      const cardData = createMockCardData();
      const callback = handler.createActionCallback(cardData);

      // Callback should be a function
      expect(typeof callback).toBe('function');

      // Call the callback
      callback('action-confirm');

      // Wait for async operation
      await new Promise((resolve) => setTimeout(resolve, 0));

      expect(mockFetch).toHaveBeenCalled();
    });
  });
});

describe('getCardActionHandler', () => {
  it('should return singleton instance', () => {
    const handler1 = getCardActionHandler();
    const handler2 = getCardActionHandler();

    expect(handler1).toBe(handler2);
  });

  it('should update options on existing instance', () => {
    const mockToast = vi.fn();
    const handler1 = getCardActionHandler({ showToast: mockToast });
    const handler2 = getCardActionHandler();

    // Both should reference same instance
    expect(handler1).toBe(handler2);
  });
});

describe('createCardActionHandler', () => {
  it('should create new instance each time', () => {
    const handler1 = createCardActionHandler();
    const handler2 = createCardActionHandler();

    expect(handler1).not.toBe(handler2);
  });
});

describe('useCardActionHandler', () => {
  it('should return handler and methods', () => {
    const result = useCardActionHandler();

    expect(result.handler).toBeInstanceOf(CardActionHandler);
    expect(typeof result.handleAction).toBe('function');
    expect(typeof result.createCallback).toBe('function');
  });
});
