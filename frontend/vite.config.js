import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Port fixe : le backend n'autorise que http://127.0.0.1:5173 (et localhost).
export default defineConfig({
  plugins: [react()],
  server: { host: "127.0.0.1", port: 5173, strictPort: true },
});
