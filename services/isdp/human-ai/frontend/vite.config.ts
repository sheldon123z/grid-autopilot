import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      // Chat service proxy (port 8102)
      "/api/v1/chat": {
        target: "http://localhost:8102",
        changeOrigin: true,
      },
      // Scheduling service proxy (port 8103)
      "/api/v1/scheduling": {
        target: "http://localhost:8103",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api\/v1\/scheduling/, "/v1"),
      },
      // Alarm-fusion service proxy (port 8104)
      "/api/v1/alarm-fusion": {
        target: "http://localhost:8104",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api\/v1\/alarm-fusion/, ""),
        ws: true, // Enable WebSocket proxy for real-time alarms
      },
      // Diagnosis service proxy (port 8105)
      "/api/v1/diagnosis": {
        target: "http://localhost:8105",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api\/v1\/diagnosis/, ""),
      },
      // Situation awareness service proxy (port 8106)
      "/api/v1/situation": {
        target: "http://localhost:8106",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api\/v1\/situation/, "/v1"),
      },
      // Default API proxy
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: "dist",
    sourcemap: true,
  },
});
