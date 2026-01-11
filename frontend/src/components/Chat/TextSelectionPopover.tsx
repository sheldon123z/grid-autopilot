import { MessageCircle, Copy } from "lucide-react";
import { useEffect } from "react";
import { useChatStore } from "../../stores/chatStore";
import { useTextSelection } from "../../hooks/chat/useTextSelection";

export function TextSelectionPopover() {
  const selectionContext = useChatStore((state) => state.selectionContext);
  const setSelectionContext = useChatStore((state) => state.setSelectionContext);
  const openSidebar = useChatStore((state) => state.openSidebar);
  const sendMessage = useChatStore((state) => state.sendMessage);

  useTextSelection(setSelectionContext);

  useEffect(() => {
    const handleClick = (event: MouseEvent) => {
      const target = event.target as HTMLElement;
      if (target.closest("[data-selection-popover]") === null) {
        setSelectionContext(null);
      }
    };
    document.addEventListener("click", handleClick);
    return () => document.removeEventListener("click", handleClick);
  }, [setSelectionContext]);

  if (!selectionContext) return null;

  const handleSend = async () => {
    openSidebar();
    const quoted = `引用内容：\n"""\n${selectionContext.text}\n"""`;
    await sendMessage(quoted, undefined, {
      selection: {
        text: selectionContext.text,
        source: selectionContext.source || "页面内容",
      },
    });
    setSelectionContext(null);
  };

  const handleCopy = () => {
    navigator.clipboard.writeText(selectionContext.text).catch(() => undefined);
    setSelectionContext(null);
  };

  return (
    <div
      data-selection-popover
      className="fixed z-50"
      style={{
        left: selectionContext.position.x,
        top: selectionContext.position.y,
      }}
    >
      <div className="flex items-center gap-2 bg-grid-elevated border border-grid-border rounded-lg px-2 py-1 shadow-elevated">
        <button
          onClick={handleSend}
          className="flex items-center gap-1 text-xs text-grid-accent hover:text-grid-accent-bright"
        >
          <MessageCircle className="w-3.5 h-3.5" />
          发送到AI
        </button>
        <div className="w-px h-4 bg-grid-border" />
        <button
          onClick={handleCopy}
          className="flex items-center gap-1 text-xs text-grid-muted hover:text-grid-text"
        >
          <Copy className="w-3.5 h-3.5" />
          复制
        </button>
      </div>
    </div>
  );
}
