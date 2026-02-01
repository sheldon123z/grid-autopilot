/**
 * ChatWorkspace Component
 *
 * Main workspace layout that combines the chat interface with the ArtifactPane.
 * Provides a split-view experience similar to Claude's Artifacts feature.
 */

import { useEffect } from "react";
import { ArtifactPane } from "../ArtifactPane";
import { useArtifactPane } from "../../stores/artifactStore";
import { registerAllCardPlugins } from "../CardPlugin";

interface ChatWorkspaceProps {
  children: React.ReactNode;
  className?: string;
}

// Ensure plugins are registered
let pluginsInitialized = false;

/**
 * ChatWorkspace - Layout component for chat + artifacts
 *
 * Renders children (chat content) alongside the ArtifactPane when open.
 * Automatically adjusts layout when artifact pane is opened/closed.
 */
export function ChatWorkspace({ children, className = "" }: ChatWorkspaceProps) {
  const { isOpen: isArtifactPaneOpen, width: artifactPaneWidth } = useArtifactPane();

  // Initialize plugins on mount
  useEffect(() => {
    if (!pluginsInitialized) {
      registerAllCardPlugins();
      pluginsInitialized = true;
    }
  }, []);

  // Calculate main content width
  const mainContentStyle = isArtifactPaneOpen
    ? { marginRight: `${artifactPaneWidth}px` }
    : {};

  return (
    <div className={`relative flex h-full ${className}`}>
      {/* Main Content Area */}
      <main
        className="flex-1 h-full overflow-hidden transition-[margin] duration-200"
        style={mainContentStyle}
      >
        {children}
      </main>

      {/* Artifact Pane */}
      <ArtifactPane />
    </div>
  );
}

/**
 * Hook to use ChatWorkspace state
 */
export function useChatWorkspace() {
  const artifactPane = useArtifactPane();

  return {
    isArtifactPaneOpen: artifactPane.isOpen,
    artifactPaneWidth: artifactPane.width,
    openArtifact: artifactPane.open,
    closeArtifactPane: artifactPane.close,
    toggleArtifactPane: artifactPane.toggle,
    activeArtifact: artifactPane.activeArtifact,
  };
}

export default ChatWorkspace;
