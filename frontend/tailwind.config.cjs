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
          "accent-dim": "rgb(var(--grid-accent-dim-rgb) / <alpha-value>)",
          "accent-bright": "rgb(var(--grid-accent-bright-rgb) / <alpha-value>)",

          // Semantic colors
          success: "rgb(var(--grid-success-rgb) / <alpha-value>)",
          "success-dim": "#008a55",
          warning: "rgb(var(--grid-warning-rgb) / <alpha-value>)",
          "warning-dim": "#8a6300",
          danger: "rgb(var(--grid-danger-rgb) / <alpha-value>)",
          "danger-dim": "#8a2030",
          info: "rgb(var(--grid-info-rgb) / <alpha-value>)",
          "info-dim": "#4a5080",

          // Platform colors
          gmcp: "var(--gmcp-color)",
          isdp: "var(--isdp-color)",
          fcds: "var(--fcds-color)",
        },
      },
      fontFamily: {
        display: ["'Orbitron'", "ui-monospace", "monospace"],
        body: ["'Exo 2'", "system-ui", "sans-serif"],
        mono: ["'JetBrains Mono'", "ui-monospace", "monospace"],
      },
      fontSize: {
        "2xs": ["0.625rem", { lineHeight: "0.875rem" }],
        "3xs": ["0.5rem", { lineHeight: "0.75rem" }],
      },
      spacing: {
        "18": "4.5rem",
        "88": "22rem",
        "112": "28rem",
        "128": "32rem",
      },
      borderRadius: {
        "4xl": "2rem",
        "5xl": "2.5rem",
      },
      animation: {
        "pulse-slow": "pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        "pulse-fast": "pulse 1.5s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        "grid-flow": "gridFlow 30s linear infinite",
        "glow": "pulseGlow 2s ease-in-out infinite alternate",
        "glow-fast": "pulseGlow 1s ease-in-out infinite alternate",
        "scan": "scanBeam 8s ease-in-out infinite",
        "data-stream": "dataStream 2s linear infinite",
        "hexagon-spin": "spin 20s linear infinite",
        "status-pulse": "statusPulse 2s ease-in-out infinite",
        "warning-blink": "warningBlink 1.2s ease-in-out infinite",
        "fade-in": "fadeIn 0.3s ease-out",
        "slide-up": "slideUp 0.3s ease-out",
        "slide-in-right": "slideInRight 0.3s ease-out",
        "scale-in": "scaleIn 0.2s ease-out",
        "float": "float 3s ease-in-out infinite",
        "shimmer": "shimmer 1.6s ease-in-out infinite",
        "electric-border": "electricBorder 3.5s linear infinite",
        "neural-pulse": "neuralPulse 2s ease-in-out infinite",
      },
      keyframes: {
        gridFlow: {
          "0%": { backgroundPosition: "0 0" },
          "100%": { backgroundPosition: "80px 80px" },
        },
        pulseGlow: {
          "0%": {
            boxShadow: "0 0 10px rgba(var(--grid-accent-rgb), 0.38), 0 0 22px rgba(var(--grid-accent-rgb), 0.18)"
          },
          "100%": {
            boxShadow: "0 0 18px rgba(var(--grid-accent-rgb), 0.55), 0 0 38px rgba(var(--grid-accent-rgb), 0.35)"
          },
        },
        scanBeam: {
          "0%": { top: "-4px", opacity: "0" },
          "8%": { opacity: "1" },
          "92%": { opacity: "1" },
          "100%": { top: "100%", opacity: "0" },
        },
        dataStream: {
          "0%": { transform: "translateY(-100%)", opacity: "0" },
          "12%": { opacity: "1" },
          "88%": { opacity: "1" },
          "100%": { transform: "translateY(100%)", opacity: "0" },
        },
        statusPulse: {
          "0%, 100%": { opacity: "1", boxShadow: "0 0 10px currentColor" },
          "50%": { opacity: "0.75", boxShadow: "0 0 18px currentColor, 0 0 28px currentColor" },
        },
        warningBlink: {
          "0%, 100%": { opacity: "1", boxShadow: "0 0 10px rgba(var(--grid-warning-rgb), 0.65)" },
          "50%": { opacity: "0.55", boxShadow: "0 0 18px rgba(var(--grid-warning-rgb), 0.85)" },
        },
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideUp: {
          "0%": { opacity: "0", transform: "translateY(14px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        slideInRight: {
          "0%": { opacity: "0", transform: "translateX(28px)" },
          "100%": { opacity: "1", transform: "translateX(0)" },
        },
        scaleIn: {
          "0%": { opacity: "0", transform: "scale(0.9)" },
          "100%": { opacity: "1", transform: "scale(1)" },
        },
        float: {
          "0%, 100%": { transform: "translateY(0)" },
          "50%": { transform: "translateY(-10px)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
        electricBorder: {
          "0%": { backgroundPosition: "200% 0" },
          "100%": { backgroundPosition: "-200% 0" },
        },
        neuralPulse: {
          "0%, 100%": { boxShadow: "0 0 0 0 currentColor", opacity: "0.55" },
          "50%": { boxShadow: "0 0 0 10px currentColor", opacity: "0" },
        },
      },
      backgroundImage: {
        "circuit-pattern": `url("data:image/svg+xml,%3Csvg width='80' height='80' viewBox='0 0 80 80' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' stroke='%23ffffff' stroke-width='0.3' opacity='0.04'%3E%3Cpath d='M40 0v80M0 40h80M20 0v80M60 0v80M0 20h80M0 60h80'/%3E%3Ccircle cx='40' cy='40' r='3'/%3E%3Ccircle cx='20' cy='20' r='1.5'/%3E%3Ccircle cx='60' cy='20' r='1.5'/%3E%3Ccircle cx='20' cy='60' r='1.5'/%3E%3Ccircle cx='60' cy='60' r='1.5'/%3E%3C/g%3E%3C/svg%3E")`,
        "hex-pattern": `url("data:image/svg+xml,%3Csvg width='28' height='49' viewBox='0 0 28 49' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' stroke='%23ffffff' stroke-width='0.3' opacity='0.04'%3E%3Cpath d='M13.99 9.25l13 7.5v15l-13 7.5L1 31.75v-15l12.99-7.5zM3 17.9v12.7l10.99 6.34 11-6.35V17.9l-11-6.34L3 17.9z'/%3E%3C/g%3E%3C/svg%3E")`,
        "dot-grid": `url("data:image/svg+xml,%3Csvg width='24' height='24' viewBox='0 0 24 24' xmlns='http://www.w3.org/2000/svg'%3E%3Ccircle cx='12' cy='12' r='1' fill='%23ffffff' opacity='0.04'/%3E%3C/svg%3E")`,
        "gradient-radial": "radial-gradient(var(--tw-gradient-stops))",
        "gradient-conic": "conic-gradient(from 180deg at 50% 50%, var(--tw-gradient-stops))",
      },
      boxShadow: {
        "glow-sm": "0 0 12px var(--tw-shadow-color), 0 0 24px var(--tw-shadow-color)",
        "glow-md": "0 0 18px var(--tw-shadow-color), 0 0 36px var(--tw-shadow-color), 0 0 54px var(--tw-shadow-color)",
        "glow-lg": "0 0 24px var(--tw-shadow-color), 0 0 48px var(--tw-shadow-color), 0 0 72px var(--tw-shadow-color)",
        "inner-glow": "inset 0 0 24px var(--tw-shadow-color)",
        "panel": "0 6px 28px rgba(0, 0, 0, 0.35), inset 0 1px 0 rgba(255, 255, 255, 0.04)",
        "elevated": "0 12px 50px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.06)",
        "electric": "0 0 20px rgba(var(--grid-accent-rgb), 0.4), 0 0 40px rgba(var(--grid-accent-rgb), 0.2)",
      },
      backdropBlur: {
        xs: "2px",
      },
      transitionDuration: {
        "250": "250ms",
        "280": "280ms",
        "350": "350ms",
        "400": "400ms",
      },
      transitionTimingFunction: {
        "power": "cubic-bezier(0.4, 0, 0.2, 1)",
      },
    },
  },
  plugins: [],
  // Safelist for dynamic classes
  safelist: [
    {
      pattern: /bg-(grid|gmcp|isdp|fcds)-(accent|success|warning|danger|info)/,
      variants: ["hover", "focus", "group-hover"],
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
    {
      pattern: /from-(grid|gmcp|isdp|fcds)-(accent|success|warning|danger|info)/,
    },
    {
      pattern: /to-(grid|gmcp|isdp|fcds)-(accent|success|warning|danger|info)/,
    },
    {
      pattern: /ring-(grid|gmcp|isdp|fcds)-(accent|success|warning|danger|info)/,
    },
    // Animation utilities
    {
      pattern: /animation-delay-(75|100|150|200|300|500|700|1000)/,
    },
  ],
};
