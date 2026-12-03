import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

// Set API_PROXY_TARGET if the local backend uses a different port.
const apiTarget = process.env.API_PROXY_TARGET ?? 'http://127.0.0.1:8000';

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // Emit every asset as a file: the security policy blocks fonts inlined as data URLs.
  build: { assetsInlineLimit: 0 },
  server: {
    port: 5173,
    // Keeps one origin during development, matching production.
    // "ws" also forwards the chat WebSocket.
    proxy: { '/api': { target: apiTarget, ws: true } },
  },
});
