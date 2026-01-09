/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        grid: {
          // Core backgrounds - using RGB format for opacity support
          bg: "rgb(var(--grid-bg-rgb) / <alpha-value>)",
          surface: "rgb(var(--grid-surface-rgb) / <alpha-value>)",
          panel: "rgb(var(--grid-panel-rgb) / <alpha-value>)",
          elevated: "rgb(var(--grid-elevated-rgb) / <alpha-value>)",
          // Borders & dividers
          border: "rgb(var(--grid-border-rgb) / <alpha-value>)",
          "border-bright": "rgb(var(--grid-border-bright-rgb) / <alpha-value>)",
          // Text
          text: "rgb(var(--grid-text-rgb) / <alpha-value>)",
          muted: "rgb(var(--grid-muted-rgb) / <alpha-value>)",
          dim: "rgb(var(--grid-dim-rgb) / <alpha-value>)",
          // Accent colors - Electric power theme
          accent: "rgb(var(--grid-accent-rgb) / <alpha-value>)",
          "accent-dim": "#007a99",
          "accent-bright": "#4df0ff",
          // Semantic colors
          success: "#00ff9d",
          "success-dim": "#008a55",
          warning: "#ffb800",
          "warning-dim": "#8a6300",
          danger: "#ff3d5a",
          "danger-dim": "#8a2030",
          info: "#7c8aff",
          "info-dim": "#4a5080",
          // Platform colors
          gmcp: "#00d4aa", // Teal for data cognition
          isdp: "#6366f1", // Indigo for scheduling
          fcds: "#f43f5e", // Rose for fault handling
        },
      },
      fontFamily: {
        display: ["'JetBrains Mono'", "ui-monospace", "monospace"],
        body: ["'IBM Plex Sans'", "system-ui", "sans-serif"],
        mono: ["'Fira Code'", "ui-monospace", "monospace"],
      },
      fontSize: {
        "2xs": ["0.625rem", { lineHeight: "0.875rem" }],
      },
      spacing: {
        "18": "4.5rem",
        "88": "22rem",
        "112": "28rem",
        "128": "32rem",
      },
      animation: {
        "pulse-slow": "pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        "pulse-fast": "pulse 1.5s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        "grid-flow": "gridFlow 30s linear infinite",
        "glow": "glow 2s ease-in-out infinite alternate",
        "glow-fast": "glow 1s ease-in-out infinite alternate",
        "scan": "scan 6s ease-in-out infinite",
        "data-stream": "dataStream 2s linear infinite",
        "hexagon-spin": "hexagonSpin 20s linear infinite",
        "status-pulse": "statusPulse 2s ease-in-out infinite",
        "fade-in": "fadeIn 0.3s ease-out",
        "slide-up": "slideUp 0.3s ease-out",
        "slide-in-right": "slideInRight 0.3s ease-out",
        "scale-in": "scaleIn 0.2s ease-out",
      },
      keyframes: {
        gridFlow: {
          "0%": { backgroundPosition: "0 0" },
          "100%": { backgroundPosition: "60px 60px" },
        },
        glow: {
          "0%": { boxShadow: "0 0 5px currentColor, 0 0 10px currentColor, inset 0 0 5px currentColor" },
          "100%": { boxShadow: "0 0 15px currentColor, 0 0 30px currentColor, inset 0 0 10px currentColor" },
        },
        scan: {
          "0%": { transform: "translateY(-100%)", opacity: 0.3 },
          "50%": { opacity: 0.6 },
          "100%": { transform: "translateY(100vh)", opacity: 0.3 },
        },
        dataStream: {
          "0%": { transform: "translateY(-100%)" },
          "100%": { transform: "translateY(100%)" },
        },
        hexagonSpin: {
          "0%": { transform: "rotate(0deg)" },
          "100%": { transform: "rotate(360deg)" },
        },
        statusPulse: {
          "0%, 100%": { opacity: 1, transform: "scale(1)" },
          "50%": { opacity: 0.6, transform: "scale(0.95)" },
        },
        fadeIn: {
          "0%": { opacity: 0 },
          "100%": { opacity: 1 },
        },
        slideUp: {
          "0%": { opacity: 0, transform: "translateY(10px)" },
          "100%": { opacity: 1, transform: "translateY(0)" },
        },
        slideInRight: {
          "0%": { opacity: 0, transform: "translateX(20px)" },
          "100%": { opacity: 1, transform: "translateX(0)" },
        },
        scaleIn: {
          "0%": { opacity: 0, transform: "scale(0.95)" },
          "100%": { opacity: 1, transform: "scale(1)" },
        },
      },
      backgroundImage: {
        "circuit-pattern": `url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' stroke='%23243040' stroke-width='0.5'%3E%3Cpath d='M30 0v60M0 30h60M15 0v60M45 0v60M0 15h60M0 45h60'/%3E%3Ccircle cx='30' cy='30' r='2'/%3E%3Ccircle cx='15' cy='15' r='1'/%3E%3Ccircle cx='45' cy='15' r='1'/%3E%3Ccircle cx='15' cy='45' r='1'/%3E%3Ccircle cx='45' cy='45' r='1'/%3E%3C/g%3E%3C/svg%3E")`,
        "hex-pattern": `url("data:image/svg+xml,%3Csvg width='28' height='49' viewBox='0 0 28 49' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' stroke='%23243040' stroke-width='0.5'%3E%3Cpath d='M13.99 9.25l13 7.5v15l-13 7.5L1 31.75v-15l12.99-7.5zM3 17.9v12.7l10.99 6.34 11-6.35V17.9l-11-6.34L3 17.9zM0 15l12.98-7.5V0h-2v6.35L0 12.69v2.3zm0 18.5L12.98 41v8h-2v-6.85L0 35.81v-2.3zM15 0v7.5L27.99 15H28v-2.31h-.01L17 6.35V0h-2zm0 49v-8l12.99-7.5H28v2.31h-.01L17 42.15V49h-2z'/%3E%3C/g%3E%3C/svg%3E")`,
        "dot-grid": `url("data:image/svg+xml,%3Csvg width='20' height='20' viewBox='0 0 20 20' xmlns='http://www.w3.org/2000/svg'%3E%3Ccircle cx='10' cy='10' r='1' fill='%23243040'/%3E%3C/svg%3E")`,
        "gradient-radial": "radial-gradient(var(--tw-gradient-stops))",
        "gradient-conic": "conic-gradient(from 180deg at 50% 50%, var(--tw-gradient-stops))",
      },
      boxShadow: {
        "glow-sm": "0 0 10px var(--tw-shadow-color), 0 0 20px var(--tw-shadow-color)",
        "glow-md": "0 0 15px var(--tw-shadow-color), 0 0 30px var(--tw-shadow-color), 0 0 45px var(--tw-shadow-color)",
        "glow-lg": "0 0 20px var(--tw-shadow-color), 0 0 40px var(--tw-shadow-color), 0 0 60px var(--tw-shadow-color)",
        "inner-glow": "inset 0 0 20px var(--tw-shadow-color)",
        "panel": "0 4px 20px rgba(0, 0, 0, 0.4), 0 0 1px rgba(0, 229, 255, 0.1)",
        "elevated": "0 8px 32px rgba(0, 0, 0, 0.5), 0 0 1px rgba(0, 229, 255, 0.2)",
      },
      borderRadius: {
        "4xl": "2rem",
      },
      backdropBlur: {
        xs: "2px",
      },
      transitionDuration: {
        "400": "400ms",
      },
    },
  },
  plugins: [],
  // Safelist for dynamic classes
  safelist: [
    {
      pattern: /bg-(grid|gmcp|isdp|fcds)-(accent|success|warning|danger|info)/,
      variants: ["hover", "focus"],
    },
    {
      pattern: /text-(grid|gmcp|isdp|fcds)-(accent|success|warning|danger|info)/,
    },
    {
      pattern: /border-(grid|gmcp|isdp|fcds)-(accent|success|warning|danger|info)/,
    },
    {
      pattern: /shadow-(grid|gmcp|isdp|fcds)-(accent|success|warning|danger|info)/,
    },
  ],
};
