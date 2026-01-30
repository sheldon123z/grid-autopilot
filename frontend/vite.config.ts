import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin, type Connect } from "vite";
import * as path from "path";
import * as url from "url";
import * as fs from "fs";

// eslint-disable-next-line @typescript-eslint/naming-convention
const __dirname = path.dirname(url.fileURLToPath(import.meta.url));

// Plugin to serve 3D model files from data directory
function serveModelsPlugin(): Plugin {
  const modelsDir = path.resolve(__dirname, "../data/3d_models");

  return {
    name: "serve-3d-models",
    configureServer(server) {
      const middleware: Connect.NextHandleFunction = (req, res, next) => {
        const reqUrl = req.url;
        if (reqUrl?.startsWith("/models/")) {
          const modelPath = reqUrl.replace("/models/", "");
          const fullPath = path.join(modelsDir, modelPath);

          if (fs.existsSync(fullPath) && fs.statSync(fullPath).isFile()) {
            // Set appropriate content type for GLB files
            if (fullPath.endsWith(".glb")) {
              res.setHeader("Content-Type", "model/gltf-binary");
            } else if (fullPath.endsWith(".gltf")) {
              res.setHeader("Content-Type", "model/gltf+json");
            }
            res.setHeader("Access-Control-Allow-Origin", "*");
            fs.createReadStream(fullPath).pipe(res);
            return;
          }
        }
        next();
      };
      server.middlewares.use(middleware);
    },
  };
}

export default defineConfig({
  plugins: [react(), serveModelsPlugin()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  // Specify additional public asset directories for 3D models
  publicDir: "public",
  server: {
    port: 3000,
    host: true, // 监听所有网络接口
    strictPort: false,
    // 允许的主机列表（用于反向代理、内网穿透等场景）
    allowedHosts: [
      "localhost",
      ".localhost",
      "127.0.0.1",
      "192.168.110.18",
      "192.168.64.1",
      "32344p806n.vicp.fun",
      ".vicp.fun", // 允许所有 vicp.fun 子域名
    ],
    // Serve 3D model files from data directory
    fs: {
      allow: [
        // Default includes
        path.resolve(__dirname),
        // Allow serving 3D models from data directory
        path.resolve(__dirname, "../data/3d_models"),
      ],
    },
    proxy: {
      // ============================================
      // User Management Service (用户管理服务) - port 8000
      // ============================================

      // Auth endpoints (port 8000)
      "/api/v1/auth": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },

      // User management endpoints (port 8000)
      "/api/v1/users": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },

      // Role management endpoints (port 8000)
      "/api/v1/roles": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },

      // Organization management endpoints (port 8000)
      "/api/v1/organizations": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },

      // ============================================
      // ISDP Services (智能调度决策平台)
      // ============================================

      // Chat service proxy (port 8113)
      "/api/v1/chat": {
        target: "http://localhost:8113",
        changeOrigin: true,
      },

      // Scheduling service proxy (port 8103)
      "/api/v1/scheduling": {
        target: "http://localhost:8103",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/v1\/scheduling/, "/v1"),
      },

      // Agent sessions (part of scheduling service)
      "/api/v1/agent": {
        target: "http://localhost:8103",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/v1\/agent/, "/v1/agent"),
      },

      // LLM multi-provider API (Chat service - port 8102)
      // This provides /providers, /models, /config, /chat/completions with multi-provider support
      "/api/isdp/llm/v1": {
        target: "http://localhost:8102",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/isdp\/llm\/v1/, "/api/v1/llm"),
      },

      // LLM Engine service proxy (port 8107) - legacy templates API
      "/api/isdp/llm": {
        target: "http://localhost:8107",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/isdp\/llm/, ""),
      },

      // Retrieval service proxy (port 8108)
      "/api/isdp/retrieval": {
        target: "http://localhost:8108",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/isdp\/retrieval/, ""),
      },

      // Risk-check service proxy (port 8109)
      "/api/isdp/risk": {
        target: "http://localhost:8109",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/isdp\/risk/, ""),
      },

      // Ticket-gen service proxy (port 8110)
      "/api/isdp/ticket": {
        target: "http://localhost:8110",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/isdp\/ticket/, ""),
      },

      // Task-graph service proxy (port 8015)
      "/api/isdp/task-graph": {
        target: "http://localhost:8015",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/isdp\/task-graph/, ""),
      },

      // ============================================
      // FCDS Services (故障协同处置系统)
      // ============================================

      // Alarm-fusion service proxy (port 8104)
      "/api/v1/alarm-fusion": {
        target: "http://localhost:8104",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/v1\/alarm-fusion/, ""),
        ws: true, // Enable WebSocket proxy for real-time alarms
      },

      // Legacy alarm API path (for api/client.ts compatibility)
      "/api/fcds/alarm": {
        target: "http://localhost:8104",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/fcds\/alarm/, ""),
        ws: true,
      },

      // Diagnosis service proxy (port 8105)
      "/api/v1/diagnosis": {
        target: "http://localhost:8105",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/v1\/diagnosis/, ""),
      },

      // Legacy diagnosis API path
      "/api/fcds/diagnosis": {
        target: "http://localhost:8105",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/fcds\/diagnosis/, ""),
      },

      // Situation awareness service proxy (port 8106)
      "/api/v1/situation": {
        target: "http://localhost:8106",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/v1\/situation/, "/v1"),
      },

      // Legacy situation API path
      "/api/fcds/situation": {
        target: "http://localhost:8106",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/fcds\/situation/, ""),
      },

      // Decision service proxy (port 8111)
      "/api/fcds/decision": {
        target: "http://localhost:8111",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/fcds\/decision/, ""),
      },

      // ============================================
      // Model Forge Service (3D模型生成)
      // ============================================

      // Model-forge service proxy (port 8088)
      "/api/model-forge": {
        target: "http://localhost:8088",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/model-forge/, "/api/v1"),
      },

      // ============================================
      // GMCP Services (电网多模态认知平台)
      // ============================================

      // Data-ingestion service proxy (port 8201)
      "/api/gmcp/data-ingestion": {
        target: "http://localhost:8201",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/gmcp\/data-ingestion/, ""),
      },

      // Time-series service proxy (port 8202)
      "/api/gmcp/time-series": {
        target: "http://localhost:8202",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/gmcp\/time-series/, ""),
      },

      // Topology service proxy (port 8203)
      "/api/gmcp/topology": {
        target: "http://localhost:8203",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/gmcp\/topology/, ""),
      },

      // Knowledge service proxy (port 8204)
      "/api/gmcp/knowledge": {
        target: "http://localhost:8204",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/gmcp\/knowledge/, ""),
      },

      // Consistency service proxy (port 8205)
      "/api/gmcp/consistency": {
        target: "http://localhost:8205",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/gmcp\/consistency/, ""),
      },

      // Vision service proxy (port 8206)
      "/api/gmcp/vision": {
        target: "http://localhost:8206",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/gmcp\/vision/, ""),
      },

      // NLP service proxy (port 8207)
      "/api/gmcp/nlp": {
        target: "http://localhost:8207",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/gmcp\/nlp/, ""),
      },

      // Digital-twin service proxy (port 8208)
      "/api/v1/digital-twin": {
        target: "http://localhost:8208",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api\/v1\/digital-twin/, "/v1"),
        ws: true, // Enable WebSocket proxy for real-time updates
      },

      // Digital-twin WebSocket proxy
      "/ws/digital-twin": {
        target: "ws://localhost:8208",
        changeOrigin: true,
        ws: true,
        rewrite: (p) => p.replace(/^\/ws\/digital-twin/, "/ws"),
      },

      // ============================================
      // Health & Metrics (Gateway)
      // ============================================

      // Health check endpoints (API Gateway)
      "/api/health": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },

      // Default API proxy (API Gateway - port 8000)
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: "dist",
    // 仅在开发环境启用 sourcemap，生产环境关闭以减少 ~30% 构建体积
    sourcemap: process.env.NODE_ENV !== "production",
    // Production build optimizations
    rollupOptions: {
      output: {
        // Manual chunk splitting for better caching and smaller initial bundle
        manualChunks(id) {
          // Core React - smallest possible initial bundle
          if (id.includes("react-dom")) {
            return "react-dom";
          }
          if (id.includes("node_modules/react/") || id.includes("node_modules/react-router")) {
            return "react-core";
          }

          // UI components - split by usage frequency
          if (id.includes("@radix-ui")) {
            // Frequently used components in one chunk
            if (
              id.includes("dialog") ||
              id.includes("dropdown") ||
              id.includes("tooltip")
            ) {
              return "ui-core";
            }
            // Less frequently used components
            return "ui-extra";
          }

          // Animation library - lazy load
          if (id.includes("framer-motion")) {
            return "animation";
          }

          // 3D rendering - completely separate, lazy loaded
          if (
            id.includes("three") ||
            id.includes("@react-three")
          ) {
            return "three-vendor";
          }

          // Charts - split by library for granular loading
          if (id.includes("echarts")) {
            return "echarts-vendor";
          }
          if (id.includes("recharts")) {
            return "recharts-vendor";
          }

          // Graph library - separate chunk
          if (id.includes("@antv/g6")) {
            return "graph-vendor";
          }

          // Monaco editor - large, lazy load
          if (id.includes("monaco-editor") || id.includes("@monaco-editor")) {
            return "monaco-vendor";
          }

          // Sandpack - large, lazy load
          if (id.includes("@codesandbox/sandpack")) {
            return "sandpack-vendor";
          }

          // PDF viewer - lazy load
          if (id.includes("react-pdf") || id.includes("pdfjs-dist")) {
            return "pdf-vendor";
          }

          // Markdown processing
          if (id.includes("react-markdown") || id.includes("remark")) {
            return "markdown-vendor";
          }

          // State management & utilities - always needed
          if (id.includes("zustand")) {
            return "state";
          }
          if (id.includes("lodash-es")) {
            return "lodash";
          }

          // Keep other node_modules in vendor chunk
          if (id.includes("node_modules")) {
            return "vendor";
          }
        },
      },
    },
    // Chunk size warning limit (200kb for stricter monitoring)
    chunkSizeWarningLimit: 200,
    // Minification options
    minify: "terser",
    terserOptions: {
      compress: {
        drop_console: true, // Remove console.log in production
        drop_debugger: true,
        // Single pass compression (sufficient for most cases, faster build)
        passes: 1,
        pure_funcs: ["console.info", "console.debug", "console.warn"],
      },
      mangle: {
        safari10: true, // Safari 10 compatibility
      },
    },
    // Enable CSS code splitting
    cssCodeSplit: true,
    // Target modern browsers for smaller bundles
    target: "es2020",
    // Inline small assets
    assetsInlineLimit: 4096,
  },
  // Build performance optimizations
  optimizeDeps: {
    include: [
      "react",
      "react-dom",
      "react-router-dom",
      "zustand",
      "clsx",
      "tailwind-merge",
      "lucide-react",
    ],
    // Exclude heavy libraries from pre-bundling - they're lazy loaded
    exclude: [
      "@react-three/fiber",
      "@react-three/drei",
      "three",
      "@antv/g6",
      "@monaco-editor/react",
      "@codesandbox/sandpack-react",
      "react-pdf",
    ],
  },
  // Enable esbuild for faster development
  esbuild: {
    // Remove console in production
    drop: process.env.NODE_ENV === "production" ? ["console", "debugger"] : [],
  },
});
