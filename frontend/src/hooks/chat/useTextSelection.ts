import { useEffect } from "react";
import type { SelectionContext } from "../../types/chat";

export function useTextSelection(
  onChange: (context: SelectionContext | null) => void
) {
  useEffect(() => {
    const handleSelection = () => {
      const selection = window.getSelection();
      if (!selection || selection.isCollapsed) {
        onChange(null);
        return;
      }

      const text = selection.toString().trim();
      if (!text) {
        onChange(null);
        return;
      }

      const range = selection.getRangeAt(0);
      const rect = range.getBoundingClientRect();
      const activeElement = document.activeElement as HTMLElement | null;
      if (activeElement && (activeElement.tagName === "INPUT" || activeElement.tagName === "TEXTAREA")) {
        return;
      }

      onChange({
        text,
        position: {
          x: rect.left + rect.width / 2,
          y: rect.top - 12,
        },
        source: window.location.pathname,
      });
    };

    document.addEventListener("mouseup", handleSelection);
    document.addEventListener("keyup", handleSelection);

    return () => {
      document.removeEventListener("mouseup", handleSelection);
      document.removeEventListener("keyup", handleSelection);
    };
  }, [onChange]);
}
