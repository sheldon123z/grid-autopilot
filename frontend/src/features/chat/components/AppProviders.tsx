// ============================================
// App Providers - Unified Provider Component
// Consolidates ChatProvider + PlatformChatProvider
// ============================================

import { ReactNode } from "react";
import { ChatProvider, PlatformChatProvider } from "../../../components/Chat";

interface AppProvidersProps {
  children: ReactNode;
}

/**
 * Unified providers component that consolidates all chat-related providers
 * This simplifies the App.tsx structure and reduces nesting
 */
export function AppProviders({ children }: AppProvidersProps) {
  return (
    <ChatProvider>
      <PlatformChatProvider enabledPlatforms={["gmcp", "isdp", "fcds"]}>
        {children}
      </PlatformChatProvider>
    </ChatProvider>
  );
}
