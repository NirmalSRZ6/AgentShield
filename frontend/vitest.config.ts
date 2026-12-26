import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  test: {
    include: ['tests/**/*.ui.test.tsx'],
    environment: 'jsdom',
    testTimeout: 90000,
    coverage: {
      provider: 'v8',
      include: ['src/**/*.{ts,tsx}', 'demo/**/*.tsx'],
      reporter: ['text', 'json-summary'],
    },
  },
})
