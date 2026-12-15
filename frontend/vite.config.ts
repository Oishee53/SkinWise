/// <reference types="vitest/config" />
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "0.0.0.0",
    port: 5173,
    strictPort: true,
    // The browser test reaches this server by this name (see compose.yaml).
    allowedHosts: ["skinwise-web"],
    // The API compares the Origin header with the Host header, so the proxy must keep the
    // browser's Host. (The string shorthand for a proxy target replaces it.)
    proxy: { "/api": { target: "http://api:8000", changeOrigin: false } },
  },
  test: { environment: "jsdom" },
});
