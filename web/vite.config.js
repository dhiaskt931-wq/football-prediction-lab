import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The browser calls the API directly (VITE_API_URL, default http://localhost:8001).
// The API allows this through CORS (FPL_CORS_ORIGINS).
export default defineConfig({
  plugins: [react()],
});
