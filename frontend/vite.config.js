import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    proxy: {
      "/ws": { target: "http://127.0.0.1:8000", ws: true },
      "/upload": "http://127.0.0.1:8000",
      "/health": "http://127.0.0.1:8000",
      "/demo": "http://127.0.0.1:8000",
      // API only — do not proxy `/voice` or `/threat` (those are React Router page paths)
      "/voice/analyze": "http://127.0.0.1:8000",
      "/threat/url": "http://127.0.0.1:8000",
      "/threat/qr": "http://127.0.0.1:8000",
      "/threat/file": "http://127.0.0.1:8000",
    },
  },
});
