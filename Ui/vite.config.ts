import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

function manualChunks(id: string): string | undefined {
  const ruta = id.replace(/\\/g, "/");

  if (
    ruta.includes("/node_modules/react/") ||
    ruta.includes("/node_modules/react-dom/") ||
    ruta.includes("/node_modules/scheduler/")
  ) {
    return "vendor-react";
  }

  if (ruta.includes("/node_modules/lucide-react/")) {
    return "vendor-iconos";
  }

  if (
    ruta.includes("/Src/Modulos/Diseno/") ||
    ruta.includes("/Src/Modulos/Lienzo/") ||
    ruta.includes("/Src/Modulos/MediaLab/") ||
    ruta.includes("/Src/Modulos/Plantillas/") ||
    ruta.includes("/Src/Modulos/Flujos/") ||
    ruta.includes("/Src/Modulos/Publicacion/")
  ) {
    return "modulo-marketing";
  }

  return undefined;
}

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {
      output: {
        manualChunks,
      },
    },
  },
  server: {
    host: "127.0.0.1",
    port: 5174,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8766",
        changeOrigin: true,
      },
    },
  },
});
