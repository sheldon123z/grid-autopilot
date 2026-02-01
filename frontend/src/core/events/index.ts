// ============================================
// Events Barrel Export
// ============================================

export { EventBus, eventBus } from "./EventBus";
export type { Event, EventHandler } from "./EventBus";
export { EventTopics, createTypedEvent } from "./topics";
export type { EventTopic, EventPayloads } from "./topics";

// Example Usage:
// import { eventBus, EventTopics } from "./core/events";
//
// // Subscribe to an event
// const unsubscribe = eventBus.subscribe(EventTopics.LLM_PROVIDER_CHANGED, ({ providerId }) => {
//   console.log("Provider changed to:", providerId);
// });
//
// // Publish an event
// eventBus.publish(EventTopics.LLM_PROVIDER_CHANGED, { providerId: "openai" });
//
// // Clean up
// unsubscribe();
//
// // Type-safe event creation
// import { createTypedEvent } from "./core/events";
//
// const event = createTypedEvent(EventTopics.AGENT_EXECUTION_STARTED, {
//   executionId: "exec-123",
//   agentId: "agent-456",
// });
