/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        night: "#0f110d",
        "night-deep": "#0a0a0c",
        paper: "#f0e5c8",
        dots: "#c9d4b8",
        tech: "#7fa8a3",
        muted: "#7f8a6a",
        ink: "#111111",
        line: "rgba(240, 229, 200, 0.08)",
        "line-strong": "rgba(240, 229, 200, 0.16)",
        card: "#171a15",
        "card-subtle": "#121510",
        "card-elevated": "#1d2119",
        surface: "#121215",
        "surface-raised": "#161619",
        "surface-bar": "#141417",
        accent: "#7fa8a3",
        "accent-dim": "#c9d4b8",
        verified: "#62c370",
        suspicious: "#e0533c",
        inconclusive: "#e0a93c",
        alert: "#ef4444",
        caution: "#f59e0b",
        hairline: "rgba(255, 255, 255, 0.1)",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "Segoe UI", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "monospace"],
        serif: ["Instrument Serif", "EB Garamond", "Georgia", "serif"],
      },
      borderRadius: {
        xl: "1rem",
        "2xl": "1.25rem",
        "3xl": "1.5rem",
      },
      boxShadow: {
        glow: "0 0 12px rgba(127, 168, 163, 0.25)",
      },
    },
  },
  plugins: [],
};