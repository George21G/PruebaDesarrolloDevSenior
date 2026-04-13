import path from "node:path";
import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const dir = path.dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@ttl": path.resolve(dir, "../ejercicio_3_ttl_cache.mjs"),
    },
  },
  server: {
    port: 5173,
  },
});
