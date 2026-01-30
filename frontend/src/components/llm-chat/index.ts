/**
 * LLM Chat Components Index
 *
 * Reusable components for the LLM Assistant chat interface.
 */

// Avatar components
export { AIAvatar, UserAvatar } from "./ChatAvatars";

// Animation components
export { ThinkingDots } from "./ThinkingDots";

// Message components
export { Message, messageVariants, processLLMResponse } from "./ChatMessage";
export { StreamingMessage } from "./StreamingMessage";

// UI components
export { TemplateSelector, templateCategories, mockTemplates } from "./TemplateSelector";
export { ProviderSelector, providerDisplayInfo } from "./ProviderSelector";
export { ChatSettings } from "./ChatSettings";
export { SessionSidebar, type LocalSession } from "./SessionSidebar";
