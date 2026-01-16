// ============================================
// WebSocket Manager Barrel Export
// ============================================

export { WSManager } from "./WSManager";
export * from "./types";

// Example: Create a WebSocket manager instance
// import { WSManager } from "./core/websocket";
//
// const ws = new WSManager({
//   url: "ws://localhost:8001/ws/digital-twin",
//   reconnect: {
//     enabled: true,
//     maxAttempts: 5,
//     delay: 3000,
//   },
//   heartbeat: {
//     enabled: true,
//     interval: 30000,
//     message: "ping",
//   },
//   debug: true,
// });
//
// // Subscribe to messages
// const unsubscribe = ws.subscribe("grid-state", (data) => {
//   console.log("Received grid state:", data);
// });
//
// // Connect
// await ws.connect();
//
// // Send message
// ws.send({ action: "subscribe", channel: "updates" }, "control");
//
// // Cleanup
// unsubscribe();
// ws.disconnect();
