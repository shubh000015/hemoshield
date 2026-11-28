/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        night: "#0a0a0c",
        "night-deep": "#060607",
        surface: "#121215",
        "surface-raised": "#161619",
        "surface-bar": "#141417",
        accent: "#ccff00",
        "accent-dim": "#a3e635",
        verified: "#34d399",
        alert: "#ef4444",
        caution: "#f59e0b",
        hairline: "rgba(255, 255, 255, 0.1)",
        void: "#0a0a0c",
        panel: "#121215",
        line: "rgba(255, 255, 255, 0.08)",
        pulse: "#ffffff",
        live: "#34d399",
        warn: "#f59e0b",
        kill: "#ef4444",
        mute: "#71717a",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "monospace"],
      },
      boxShadow: {
        glow: "0 0 12px rgba(204, 255, 0, 0.25)",
      },
    },
  },
  plugins: [],
};