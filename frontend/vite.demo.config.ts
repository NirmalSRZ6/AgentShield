import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vite'

export default defineConfig({
  root: 'demo',
  publicDir: false,
  plugins: [react(), tailwindcss()],
  build: {
    license: { fileName: 'assets/licenses.txt' },
    outDir: '../dist-demo',
    emptyOutDir: true,
    sourcemap: false,
    modulePreload: false,
    assetsInlineLimit: 0,
  },
})
