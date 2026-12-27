import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development (npm run dev) the React app runs on :5173 and forwards
// API and video requests to the Express server on :5000.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": "http://127.0.0.1:5000",
      "/video": "http://127.0.0.1:5000",
    },
  },
});
