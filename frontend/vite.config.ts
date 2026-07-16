import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The UI is a thin adapter: it proxies the flosslicer API in dev and only
// calls the API + renders. No algorithm logic lives here.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
  test: {
    environment: "jsdom",
    globals: true,
  },
});
