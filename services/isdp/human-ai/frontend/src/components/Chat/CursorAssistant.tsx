import { Sparkles } from "lucide-react";
import { useEffect, useState } from "react";
import { useChatStore } from "../../stores/chatStore";

interface AnchorState {
  x: number;
  y: number;
  visible: boolean;
}

const isTextInput = (element: HTMLElement | null) => {
  if (!element) return false;
  const tag = element.tagName;
  if (tag === "INPUT") {
    const type = (element as HTMLInputElement).type;
    return ["text", "search", "email", "url", "tel", "password"].includes(type);
  }
  if (tag === "TEXTAREA") return true;
  return element.isContentEditable;
};

export function CursorAssistant() {
  const [anchor, setAnchor] = useState<AnchorState>({ x: 0, y: 0, visible: false });
  const openQuickChat = useChatStore((state) => state.openQuickChat);

  useEffect(() => {
    const updatePosition = (element: HTMLElement) => {
      const rect = element.getBoundingClientRect();
      setAnchor({
        x: rect.right - 18,
        y: rect.top + rect.height / 2 - 8,
        visible: true,
      });
    };

    const handleFocusIn = (event: FocusEvent) => {
      const target = event.target as HTMLElement | null;
      if (!target || !isTextInput(target)) {
        setAnchor((prev) => ({ ...prev, visible: false }));
        return;
      }
      updatePosition(target);
    };

    const handleFocusOut = () => {
      setAnchor((prev) => ({ ...prev, visible: false }));
    };

    const handleScroll = () => {
      const active = document.activeElement as HTMLElement | null;
      if (active && isTextInput(active)) {
        updatePosition(active);
      }
    };

    document.addEventListener("focusin", handleFocusIn);
    document.addEventListener("focusout", handleFocusOut);
    window.addEventListener("scroll", handleScroll, true);
    window.addEventListener("resize", handleScroll);

    return () => {
      document.removeEventListener("focusin", handleFocusIn);
      document.removeEventListener("focusout", handleFocusOut);
      window.removeEventListener("scroll", handleScroll, true);
      window.removeEventListener("resize", handleScroll);
    };
  }, []);

  if (!anchor.visible) return null;

  return (
    <button
      className="fixed z-40 w-7 h-7 rounded-full bg-grid-accent/20 text-grid-accent hover:bg-grid-accent/30 flex items-center justify-center shadow-elevated"
      style={{ left: anchor.x, top: anchor.y }}
      onClick={() => openQuickChat({ x: anchor.x - 140, y: anchor.y + 16 })}
      title="AI 快捷输入"
    >
      <Sparkles className="w-3.5 h-3.5" />
    </button>
  );
}
