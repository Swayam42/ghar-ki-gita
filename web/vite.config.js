import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { VitePWA } from "vite-plugin-pwa";

export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: "autoUpdate",
      includeAssets: ["mark.svg", "apple-touch-icon.png", "icon-192.png", "icon-512.png", "art/krishna-flute.webp", "art/family-circle.webp", "art/shrine.webp", "art/vishvarupa.webp"],
      devOptions: { enabled: true },
      manifest: {
        name: "Ghar Ki Gita",
        short_name: "Ghar Ki Gita",
        description: "Read a verse. Ask your family. Keep their voices.",
        theme_color: "#111111",
        background_color: "#F6F5F2",
        lang: "en",
        categories: ["lifestyle", "education"],
        display: "standalone",
        orientation: "portrait",
        start_url: "/",
        icons: [
          { src: "/icon-192.png", sizes: "192x192", type: "image/png" },
          { src: "/icon-512.png", sizes: "512x512", type: "image/png" },
          { src: "/icon-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
          { src: "/mark.svg", sizes: "any", type: "image/svg+xml", purpose: "any" },
        ],
      },
      workbox: {
        navigateFallback: "/index.html",
        runtimeCaching: [
          {
            urlPattern: ({ url }) => url.pathname.startsWith("/verses") || url.pathname.startsWith("/chapters"),
            handler: "StaleWhileRevalidate",
            options: { cacheName: "gita-text" },
          },
        ],
      },
    }),
  ],
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
