import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  base: '/pta-volley-dashboard/',
  plugins: [react()],
  build: { chunkSizeWarningLimit: 900 },
})
