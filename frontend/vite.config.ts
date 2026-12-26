import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const local = {
  host: '127.0.0.1',
  strictPort: true,
  cors: false,
  proxy: {
    '^/api/health/(live|ready)$': 'http://127.0.0.1:8000',
    '/api/lab/': 'http://127.0.0.1:8000',
  },
}

export default defineConfig({
  plugins: [react(), tailwindcss()],
  build: { license: { fileName: 'assets/licenses.txt' } },
  server: { ...local, port: 5173 },
  preview: { ...local, port: 4173 },
})
