// ============================================
// Equipment Detail Modal - Composite card display
// ============================================

import React, { useEffect, useCallback } from "react";
import type { EquipmentState } from "../../types/digitalTwin";
import {
  Model3DPreviewCard,
  ParameterCard,
  TopologyCard,
  AlarmCard,
} from "./cards";

// ============================================
// Modal Props
// ============================================

interface EquipmentDetailModalProps {
  equipment: EquipmentState;
  isOpen: boolean;
  onClose: () => void;
  onLocate?: () => void;
  onViewHistory?: () => void;
}

// ============================================
// Main Modal Component
// ============================================

export function EquipmentDetailModal({
  equipment,
  isOpen,
  onClose,
  onLocate,
  onViewHistory,
}: EquipmentDetailModalProps) {
  // Handle escape key to close modal
  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
      }
    },
    [onClose]
  );

  useEffect(() => {
    if (isOpen) {
      document.addEventListener("keydown", handleKeyDown);
      document.body.style.overflow = "hidden";
    }
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      document.body.style.overflow = "";
    };
  }, [isOpen, handleKeyDown]);

  if (!isOpen) return null;

  return (
    <div className="equipment-modal-overlay" onClick={onClose}>
      <div
        className="equipment-modal-container"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Close Button */}
        <button
          className="equipment-modal-close"
          onClick={onClose}
          aria-label="Close"
        >
          <svg
            className="w-5 h-5"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M6 18L18 6M6 6l12 12"
            />
          </svg>
        </button>

        {/* Modal Content Grid */}
        <div className="equipment-modal-grid">
          {/* Left Column - 3D Preview */}
          <div className="equipment-modal-left">
            <Model3DPreviewCard equipment={equipment} />
          </div>

          {/* Right Column - Details */}
          <div className="equipment-modal-right">
            <ParameterCard equipment={equipment} />
            <TopologyCard equipment={equipment} />
          </div>
        </div>

        {/* Bottom Section - Alarms */}
        <div className="equipment-modal-bottom">
          <AlarmCard equipment={equipment} />
        </div>

        {/* Action Buttons */}
        <div className="equipment-modal-actions">
          {onViewHistory && (
            <button
              className="equipment-action-btn equipment-action-secondary"
              onClick={onViewHistory}
            >
              <svg
                className="w-4 h-4 mr-2"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
              查看历史
            </button>
          )}
          {onLocate && (
            <button
              className="equipment-action-btn equipment-action-primary"
              onClick={onLocate}
            >
              <svg
                className="w-4 h-4 mr-2"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"
                />
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M15 11a3 3 0 11-6 0 3 3 0 016 0z"
                />
              </svg>
              定位设备
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

export default EquipmentDetailModal;
