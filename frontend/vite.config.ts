import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// Node 18 환경 — Vite 6 고정 (Vite 7은 Node 18 미지원).
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    // /api 요청을 FastAPI(:8000)로 프록시 → 개발 중 CORS 불필요.
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
