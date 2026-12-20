import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), 'VITE_');
  const apiTarget = env.VITE_API_PROXY_TARGET || 'http://127.0.0.1:8000';
  let targetUrl;
  try {
    targetUrl = new URL(apiTarget);
  } catch {
    throw new Error('VITE_API_PROXY_TARGET must be a loopback HTTP(S) URL.');
  }
  if (!['http:', 'https:'].includes(targetUrl.protocol) || !['127.0.0.1', '::1', '[::1]', 'localhost'].includes(targetUrl.hostname)) {
    throw new Error('VITE_API_PROXY_TARGET must use a loopback host.');
  }

  return {
    plugins: [react()],
    cacheDir: '../.cache/vite',
    server: {
      host: '127.0.0.1',
      port: 5173,
      proxy: {
        '/api/v1': { target: targetUrl.origin, changeOrigin: false },
        '/api': { target: targetUrl.origin, changeOrigin: false },
        '/ws': { target: targetUrl.origin, changeOrigin: false, ws: true },
      },
    },
  };
});
